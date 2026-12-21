# UPROAR Asset Generator for Windows

Download the ZIP from the green Code menu of mren2304/TripoSR and extract it to a writable folder. Your earlier desktop clone can stay where it is. Use 64-bit Python 3.11 with the Python launcher and Tcl/Tk, or uv. Double-click Start-UPROAR.cmd. Initial setup downloads PyTorch and dependencies into .uproar-env. The first generation downloads TripoSR and DINO configuration from Hugging Face. Images without transparency may also download the background removal model. Allow several GB of free disk space.

Leave the sample robot selected and click Generate model. Close Unreal first to give the GPU room. If CUDA is unavailable, the generator uses the CPU. A browser preview opens locally. Rotate with the mouse and zoom with the wheel. Each run gets a separate folder under UPROAR-assets with its log, processed input, preview, GLB and OBJ. For best results, use one unobstructed subject on a transparent background.

Import model.glb in Blender as glTF 2.0. The base mesh uses vertex colors. Optional texture baking adds a PNG and textured.glb with an embedded texture. The preview always shows the vertex colors. Inspect the back and underside, set scale and orientation, and check materials and collision before using in Unreal. Characters still need rigging and may need retopology.

If setup fails, read the console. For generation failures open the latest run.log. Quick test uses the smallest grid. If only baking fails, the base GLB and OBJ should still be available. Local outputs are ignored by Git. Back them up separately before removing this folder.
