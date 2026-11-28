#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Formulário e handoff simulado: não instala nenhuma origem ou aplicativo."""
from pathlib import Path
import os,sys,tempfile,traceback
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,os.environ.get('AGP_TEST_PACKAGE',str(root)))
sys.path.insert(0,str(root/'tests'))
with tempfile.TemporaryDirectory(prefix='agp-ui-') as temporary:
    os.environ['XDG_DATA_HOME']=temporary+'/data'
    os.environ['XDG_CACHE_HOME']=temporary+'/cache'
    from agp.ui import Application
    import agp.ui as ui
    from agp.core import installation_check
    from test_core import FakeClient, PROJECT
    from gi.repository import Gio,GLib,Gtk
    app=Application();app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
    errors=[];opened=[]
    class Launcher:
        def __init__(self,file): self.file=file
        def launch(self,parent,cancellable,callback):
            opened.append(Path(self.file.get_path()).read_bytes())
            callback(self,None)
        def launch_finish(self,result): pass
    ui.Gtk.FileLauncher=Launcher
    def step(callback,delay=500):
        def run():
            try: callback()
            except BaseException as error:
                errors.append(error);traceback.print_exc();app.quit()
            return False
        GLib.timeout_add(delay,run)
    def capture(name):
        directory=Path(os.environ.get('AGP_TEST_OUTPUT','/tmp/agp-proof'));directory.mkdir(parents=True,exist_ok=True)
        window=app.get_active_window();snapshot=Gtk.Snapshot()
        Gtk.WidgetPaintable.new(window).snapshot(snapshot,window.get_width(),window.get_height())
        texture=window.get_renderer().render_texture(snapshot.to_node(),None)
        texture.save_to_png(str(directory/name))
    def start():
        window=app.get_active_window()
        print('Contexto:',installation_check()['status'])
        capture('inicio.png')
        window.client=FakeClient()
        window.project.set_text(PROJECT.github)
        window.analyze.emit('clicked')
        step(inspected)
    def inspected():
        window=app.get_active_window()
        assert window.origin is not None
        assert not window.install.get_sensitive()
        window.consent.set_active(True)
        assert window.install.get_sensitive()
        capture('origem.png')
        window.install.emit('clicked')
        assert opened==[window.origin.reference]
        assert 'não comprova' in window.status.get_text()
        window.project.set_text('https://github.com/example/other')
        assert window.origin is None and not window.install.get_sensitive()
        window.client=FakeClient()
        window.project.set_text('http://github.com/example/demo')
        window.analyze.emit('clicked')
        step(invalid)
    def invalid():
        window=app.get_active_window()
        assert window.origin is None and not window.install.get_sensitive()
        assert 'https://' in window.status.get_text()
        window.set_default_size(620,480)
        step(finish)
    def finish():
        capture('compacto.png')
        app.quit()
        print('PASS: descoberta, consentimento, referência exata, handoff simulado, edição invalida análise e erro não instala.')
    step(start,700)
    app.run([])
    if errors: raise SystemExit(1)
