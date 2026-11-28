# SPDX-License-Identifier: MIT
from pathlib import Path
import os
import shlex
import threading
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk
from . import APP_ID, VERSION
from .core import Client, DiscoveryError, installation_check

class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='Artifact Governance Platform', default_width=800, default_height=780)
        Gtk.IconTheme.get_for_display(self.get_display()).add_search_path(str(Path(__file__).parent / 'icons'))
        self.origin = None
        self.client = Client()
        self.generation = 0
        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())
        self.set_content(toolbar)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        for side in ('top','bottom','start','end'): getattr(content,'set_margin_'+side)(24)
        clamp = Adw.Clamp(maximum_size=700, child=content)
        toolbar.set_content(Gtk.ScrolledWindow(child=clamp, hscrollbar_policy=Gtk.PolicyType.NEVER))
        heading = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        heading.append(Gtk.Image(icon_name=APP_ID, pixel_size=80))
        title = Gtk.Label(label='Artifact Governance Platform', wrap=True)
        title.add_css_class('title-1'); heading.append(title)
        report = installation_check()
        self.health = Gtk.Label(label='Demonstrador instalado com sucesso' if report['status']=='installed' else 'Demonstrador em modo de desenvolvimento', wrap=True)
        self.health.add_css_class('heading'); heading.append(self.health)
        local = Gtk.Label(label=f"{report['passed']} de {report['total']} verificações locais concluídas · versão {VERSION}", wrap=True)
        local.add_css_class('dim-label'); heading.append(local)
        content.append(heading)
        self.project_group = Adw.PreferencesGroup(title='Conectar uma origem publicada', description='Informe um projeto público do GitHub que já distribua um aplicativo por Flatpak e GitHub Pages.')
        self.project = Adw.EntryRow(title='https://github.com/autor/projeto')
        self.project_group.add(self.project)
        self.analyze = Gtk.Button(label='Analisar origem')
        self.analyze.add_css_class('suggested-action'); self.analyze.add_css_class('pill')
        self.analyze.set_halign(Gtk.Align.CENTER)
        self.analyze.connect('clicked', self.inspect)
        self.project.connect('entry-activated', self.inspect)
        content.append(self.project_group); content.append(self.analyze)
        self.spinner = Gtk.Spinner(halign=Gtk.Align.CENTER, visible=False)
        content.append(self.spinner)
        self.status = Gtk.Label(label='Nenhum código do projeto informado é executado.', wrap=True, selectable=True)
        self.status.add_css_class('dim-label'); content.append(self.status)
        self.result = Adw.PreferencesGroup(title='Origem encontrada', visible=False)
        content.append(self.result)
        self.consent = Gtk.CheckButton(label='Conferi os dados e quero continuar na loja do sistema.', visible=False)
        self.consent.connect('toggled', lambda *_: self.install.set_sensitive(bool(self.origin) and self.consent.get_active()))
        content.append(self.consent)
        self.install = Gtk.Button(label='Abrir instalação na loja', sensitive=False, visible=False)
        self.install.add_css_class('suggested-action'); self.install.add_css_class('pill')
        self.install.connect('clicked', self.open_install)
        content.append(self.install)
        self.copy = Gtk.Button(label='Copiar comando de instalação', visible=False)
        self.copy.add_css_class('flat'); self.copy.connect('clicked', self.copy_command)
        content.append(self.copy)
        note = Gtk.Label(label='O Flatpak verifica as assinaturas durante a instalação. Identificar uma chave não comprova a segurança do software. A análise não vincula o binário ao código-fonte. A loja pede a confirmação e define o escopo da instalação; esta janela não altera origens diretamente.', wrap=True)
        note.add_css_class('dim-label'); content.append(note)
        self.project.connect('changed', self.project_changed)

    def project_changed(self, *_):
        self.generation += 1
        self.origin = None
        self.result.set_visible(False); self.consent.set_visible(False); self.consent.set_active(False)
        self.install.set_visible(False); self.install.set_sensitive(False); self.copy.set_visible(False)
        self.spinner.stop(); self.spinner.set_visible(False); self.analyze.set_sensitive(True)
        self.status.set_text('Analise o projeto informado antes de abrir uma instalação.')

    def inspect(self, *_):
        text = self.project.get_text()
        self.generation += 1
        generation = self.generation
        self.origin = None
        self.result.set_visible(False); self.consent.set_visible(False); self.consent.set_active(False)
        self.install.set_visible(False); self.install.set_sensitive(False); self.copy.set_visible(False)
        self.analyze.set_sensitive(False); self.spinner.set_visible(True); self.spinner.start()
        self.status.set_text('Consultando o projeto e a referência Flatpak…')
        def work():
            try:
                origin, error = self.client.discover(text), None
            except DiscoveryError as exc:
                origin, error = None, str(exc)
            except Exception:
                origin, error = None, 'Não foi possível analisar esta origem. Tente novamente.'
            GLib.idle_add(self.inspected, generation, origin, error)
        threading.Thread(target=work, daemon=True).start()

    def inspected(self, generation, origin, error):
        if generation != self.generation: return False
        self.analyze.set_sensitive(True); self.spinner.stop(); self.spinner.set_visible(False)
        if error:
            self.status.set_text(error)
            return False
        self.origin = origin
        self.result.set_visible(False)
        # Um novo grupo elimina todos os dados da análise anterior.
        parent = self.result.get_parent()
        replacement = Adw.PreferencesGroup(title='Origem encontrada')
        parent.insert_child_after(replacement, self.result)
        parent.remove(self.result); self.result = replacement
        details = [('Aplicativo', origin.title), ('Identificador', origin.application_id),
                   ('Projeto', origin.project.full_name), ('Origem', origin.repository_url),
                   ('Nome sugerido da origem', origin.remote_name), ('Canal', origin.branch),
                   ('Chave pública · impressão digital', ' '.join(origin.fingerprint[i:i+4] for i in range(0,len(origin.fingerprint),4))),
                   ('SHA-256 da referência', origin.reference_sha256), ('Commit consultado no GitHub', origin.project_commit)]
        if origin.runtime_repository: details.append(('Runtime adicional', 'Flathub, caso necessário para este aplicativo'))
        for title, value in details:
            row = Adw.ActionRow(title=title, subtitle=value)
            row.set_use_markup(False); row.set_subtitle_selectable(True)
            self.result.add(row)
        self.status.set_text('Referência identificada. Confira a origem e a chave com o mantenedor antes de confiar.')
        self.consent.set_visible(True); self.install.set_visible(True); self.copy.set_visible(True)
        return False

    def open_install(self, *_):
        if not self.origin or not self.consent.get_active(): return
        try:
            folder = Path(GLib.get_user_cache_dir()) / 'references'
            folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            # Nome derivado apenas do hash: IDs válidos podem exceder o limite de nome de arquivo.
            path = folder / (self.origin.reference_sha256 + '.flatpakref')
            with path.open('wb') as file: file.write(self.origin.reference)
            os.chmod(path, 0o600)
        except OSError:
            self.status.set_text('Não foi possível preparar a referência. Verifique o espaço e as permissões do cache.')
            return
        launcher = Gtk.FileLauncher(file=Gio.File.new_for_path(str(path)))
        def done(obj, result):
            try:
                obj.launch_finish(result)
                self.status.set_text('Pedido aberto na loja. Confirme a instalação lá; abrir o pedido não comprova que o aplicativo foi instalado.')
            except GLib.Error:
                self.status.set_text('A loja não abriu. Confira o suporte a Flatpak no sistema ou use o comando de instalação.')
        launcher.launch(self, None, done)

    def copy_command(self, *_):
        if self.origin:
            self.get_clipboard().set('flatpak install ' + shlex.quote(self.origin.reference_url))
            self.status.set_text('Comando copiado. Execute no terminal do sistema e confira a origem antes de confirmar.')

class Application(Adw.Application):
    def __init__(self): super().__init__(application_id=APP_ID)
    def do_activate(self):
        window = self.get_active_window()
        if window is None: window = Window(self)
        window.present()
