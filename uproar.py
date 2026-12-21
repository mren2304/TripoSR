"""Local TripoSR workbench. Run from Start-UPROAR.cmd on Windows."""
import sys
import os
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT / "UPROAR-assets"


def generate(source, output, resolution=128, bake=False, model_path="stabilityai/TripoSR"):
    import numpy as np
    import torch
    import trimesh
    from PIL import Image, ImageOps
    from tsr.system import TSR
    from tsr.utils import remove_background, resize_foreground

    torch.set_num_threads(min(6, os.cpu_count() or 1))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("Device:", torch.cuda.get_device_name() if device == "cuda" else "CPU")
    output.mkdir(parents=True, exist_ok=True)
    image = ImageOps.exif_transpose(Image.open(source)).convert("RGBA")
    image = remove_background(image)
    if not image.getchannel("A").getbbox():
        raise ValueError("No foreground detected. Try a transparent PNG.")
    image = resize_foreground(image, 0.85)
    canvas = Image.new("RGB", image.size, (128, 128, 128))
    canvas.paste(image, mask=image.getchannel("A"))
    canvas.save(output / "input.png")
    print("Loading TripoSR. The first launch downloads model weights.")
    model = TSR.from_pretrained(model_path, "config.yaml", "model.ckpt").to(device).eval()
    model.renderer.set_chunk_size(4096)
    with torch.no_grad():
        codes = model([canvas], device=device)
        print("Extracting geometry...")
        mesh = model.extract_mesh(codes, True, resolution=resolution)[0]
        if mesh.is_empty or not np.isfinite(mesh.vertices).all():
            raise ValueError("Invalid mesh. Try a clearer image.")
        mesh.export(output / "model.glb")
        mesh.export(output / "model.obj")
        print(len(mesh.faces), "triangles saved in", output)
        if bake:
            from tsr.bake_texture import bake_texture
            print("Baking texture...")
            data = bake_texture(mesh, model.cpu(), codes[0].cpu(), 1024)
            texture = Image.fromarray(np.clip(data["colors"] * 255, 0, 255).astype("uint8"))
            texture = texture.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            texture.save(output / "texture.png")
            textured = trimesh.Trimesh(mesh.vertices[data["vmapping"]], data["indices"],
                visual=trimesh.visual.TextureVisuals(uv=data["uvs"], image=texture), process=False)
            textured.export(output / "textured.glb")
    preview(mesh, output / "preview.html")


def preview(mesh, dest):
    import plotly.graph_objects as go
    x, y, z = mesh.vertices.T
    i, j, k = mesh.faces.T
    fig = go.Figure(go.Mesh3d(x=x, y=y, z=z, i=i, j=j, k=k,
        vertexcolor=mesh.visual.vertex_colors[:, :3], hoverinfo="skip"))
    fig.update_layout(template="plotly_dark", margin=dict(t=0,b=0,l=0,r=0),
        scene=dict(aspectmode="data", **{a+"axis":dict(visible=False) for a in "xyz"}))
    fig.write_html(str(dest), include_plotlyjs=True, auto_open=False)


def launch():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    import subprocess
    import webbrowser

    root = tk.Tk()
    root.title("UPROAR  /  Asset Generator")
    panel = ttk.Frame(root, padding=24)
    panel.pack(fill="both", expand=True)
    ttk.Label(panel, text="Image to 3D", font=("Segoe UI", 20, "bold")).pack(anchor="w")
    ttk.Label(panel, text="Use a single object with clear edges. A transparent PNG works best.").pack(pady=8)
    source = tk.StringVar(value=str(ROOT / "examples" / "robot.png"))
    def choose():
        path = filedialog.askopenfilename(filetypes=[("Concept art", "*.png *.jpg *.jpeg *.webp")])
        if path:
            source.set(path)
    ttk.Button(panel, text="Choose image", command=choose).pack(fill="x")
    ttk.Label(panel, textvariable=source, wraplength=420).pack(pady=8)
    detail = ttk.Combobox(panel, state="readonly", values=["Quick test", "Balanced", "Fine detail"])
    detail.current(0)
    detail.pack(fill="x")
    bake = tk.BooleanVar()
    ttk.Checkbutton(panel, text="Also bake a texture (slower, requires OpenGL)", variable=bake).pack(pady=10)
    status = tk.StringVar(value="The sample robot is ready for your first test.")
    LIBRARY.mkdir(exist_ok=True)

    def start():
        folder = LIBRARY / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder.mkdir()
        with (folder / "run.log").open("wb") as log:
            proc = subprocess.Popen([sys.executable, "-u", str(Path(__file__).resolve()),
                source.get(), str(folder), str([96, 160, 224][detail.current()]), str(int(bake.get()))],
                stdout=log, stderr=subprocess.STDOUT)
        button.config(state="disabled")
        def check():
            if proc.poll() is None:
                lines = (folder / "run.log").read_text(errors="replace").splitlines()
                status.set(lines[-1][:95] if lines else "Starting. First launch may take several minutes.")
                root.after(1200, check)
                return
            button.config(state="normal")
            if proc.returncode:
                status.set("Generation stopped. Check run.log in the output folder.")
                messagebox.showerror("Generation stopped", "See run.log for details. If baking failed, try the base GLB.")
                os.startfile(folder)
            else:
                status.set("Saved. Drag in the browser preview to rotate the model.")
                webbrowser.open((folder / "preview.html").as_uri())
                os.startfile(folder)
        check()

    button = ttk.Button(panel, text="Generate model", command=start)
    button.pack(fill="x")
    ttk.Button(panel, text="Open asset folder", command=lambda: os.startfile(LIBRARY)).pack(fill="x", pady=6)
    ttk.Label(panel, textvariable=status, wraplength=420).pack(pady=8)
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        launch()
    else:
        generate(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), bool(int(sys.argv[4])))
