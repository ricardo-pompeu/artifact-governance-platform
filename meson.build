project('artifact-governance-platform', version: '0.2.0', meson_version: '>=0.61.0', license: 'MIT')
python = import('python').find_installation('python3')
pkgdir = get_option('prefix') / get_option('datadir') / 'artifact-governance-platform'
install_subdir('agp', install_dir: pkgdir, exclude_directories: '__pycache__')
conf = configuration_data()
conf.set('PKGDIR', pkgdir)
configure_file(input: 'data/agp.in', output: 'agp', configuration: conf, install: true, install_dir: get_option('bindir'), install_mode: 'rwxr-xr-x')
app_id = 'io.github.ricardo_pompeu.ArtifactGovernancePlatform'
install_data('data/' + app_id + '.desktop', install_dir: get_option('datadir') / 'applications')
install_data('data/' + app_id + '.metainfo.xml', install_dir: get_option('datadir') / 'metainfo')
install_data('data/' + app_id + '.svg', install_dir: get_option('datadir') / 'icons/hicolor/scalable/apps')
test('origin-discovery', python, args: ['-m', 'unittest', 'discover', '-s', meson.project_source_root() / 'tests', '-v'], env: ['PYTHONPATH=' + meson.project_source_root()])
