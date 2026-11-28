#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Gera o AppStream de distribuição dentro do SDK, com ícones 64/128."""
import sys
from pathlib import Path
import cairo
import gi
gi.require_version('AppStream','1.0')
gi.require_version('Rsvg','2.0')
from gi.repository import AppStream, Gio, Rsvg
app_id='io.github.ricardo_pompeu.ArtifactGovernancePlatform'
prefix=Path(sys.argv[1])
reader=AppStream.Metadata.new()
reader.set_format_style(AppStream.FormatStyle.METAINFO)
reader.parse_file(Gio.File.new_for_path(str(prefix/'share/metainfo'/f'{app_id}.metainfo.xml')),AppStream.FormatKind.XML)
component=reader.get_component()
assert component.get_id()==app_id
stock=AppStream.Icon.new();stock.set_kind(AppStream.IconKind.STOCK);stock.set_name(app_id);component.add_icon(stock)
handle=Rsvg.Handle.new_from_file(str(prefix/'share/icons/hicolor/scalable/apps'/f'{app_id}.svg'))
for size in (64,128):
    directory=prefix/'share/app-info/icons/flatpak'/f'{size}x{size}';directory.mkdir(parents=True,exist_ok=True)
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,size,size)
    viewport=Rsvg.Rectangle();viewport.x=viewport.y=0;viewport.width=viewport.height=size
    handle.render_document(cairo.Context(surface),viewport)
    surface.write_to_png(str(directory/f'{app_id}.png'))
    icon=AppStream.Icon.new();icon.set_kind(AppStream.IconKind.CACHED);icon.set_name(f'{app_id}.png');icon.set_width(size);icon.set_height(size);component.add_icon(icon)
writer=AppStream.Metadata.new();writer.set_format_style(AppStream.FormatStyle.CATALOG);writer.set_origin(app_id);writer.add_component(component)
output=prefix/'share/app-info/xmls'/f'{app_id}.xml.gz';output.parent.mkdir(parents=True,exist_ok=True)
assert writer.save_catalog(str(output),AppStream.FormatKind.XML)
