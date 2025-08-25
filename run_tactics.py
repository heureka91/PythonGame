import os, sys, pathlib, importlib, arcade

ROOT = pathlib.Path.cwd()

def find_pkg_root():
    for p in ROOT.rglob("tactics/controller.py"):
        pkg_root = p.parent.parent
        if (pkg_root / "config.py").exists():
            return pkg_root
    raise SystemExit("Nem találom a csomaggyökeret (ahol tactics/controller.py és config.py együtt vannak).")

PKG_ROOT = find_pkg_root()
for d in [PKG_ROOT, PKG_ROOT/"tactics", PKG_ROOT/"io", PKG_ROOT/"core"]:
    if d.exists():
        init = d / "__init__.py"
        if not init.exists():
            init.write_text("", encoding="utf-8")

pkg_name = PKG_ROOT.name
sys.path.insert(0, str(PKG_ROOT.parent))

controller = importlib.import_module(f"{pkg_name}.tactics.controller")
cfg        = importlib.import_module(f"{pkg_name}.config")
TacticsDemoScene = getattr(controller, "TacticsDemoScene")
WIDTH, HEIGHT = cfg.WIDTH, cfg.HEIGHT

os.makedirs("saves", exist_ok=True)

class _Window(arcade.Window):
    def __init__(self):
        super().__init__(WIDTH, HEIGHT, "Tactics Demo")
        self.scene = TacticsDemoScene(save_path="saves", room_id="demo")
    def on_draw(self):
        arcade.start_render()
        self.scene.on_draw()
    def on_update(self, dt):
        self.scene.on_update(dt)
    def on_key_press(self, sym, mod):
        self.scene.on_key_press(sym, mod)
    def on_key_release(self, sym, mod):
        if hasattr(self.scene, "on_key_release"):
            self.scene.on_key_release(sym, mod)
    def on_mouse_press(self, x, y, btn, mod):
        self.scene.on_mouse_press(x, y, btn, mod)
    def on_mouse_motion(self, x, y, dx, dy):
        if hasattr(self.scene, "on_mouse_motion"):
            self.scene.on_mouse_motion(x, y, dx, dy)

if __name__ == "__main__":
    _Window()
    arcade.run()
