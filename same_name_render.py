bl_info = {
    "name": "Same Name Render",
    "author": "Ivan",
    "version": (1, 1, 0),
    "blender": (3, 0, 0),
    "location": "Output Properties > Same Name Render",
    "description": "Render output automatically matches your .blend filename. Version increment and clean names included.",
    "category": "Render",
}

import bpy
import os
import re
import glob
from bpy.app.handlers import persistent

# Video formats that get frame range appended by Blender
_VIDEO_FORMATS = {'FFMPEG', 'AVI_JPEG', 'AVI_RAW'}


class AutoRenderNamePreferences(bpy.types.AddonPreferences):
    bl_idname = __name__

    use_auto_name: bpy.props.BoolProperty(
        name="Auto Name from File",
        description="Set render output path to match .blend filename",
        default=True,
    )

    use_auto_increment: bpy.props.BoolProperty(
        name="Auto Increment Version",
        description="Add _v001, _v002... to avoid overwriting previous renders",
        default=False,
    )

    use_clean_name: bpy.props.BoolProperty(
        name="Remove Frame Range (single file only)",
        description="Removes frame numbers (e.g. 0001-0308) from filename after render. Only works for video/single-file output, ignored for image sequences",
        default=False,
    )

    output_subfolder: bpy.props.StringProperty(
        name="Subfolder",
        description="Optional subfolder next to .blend file (e.g. 'render'). Leave empty to save next to .blend",
        default="render",
    )

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "use_auto_name")
        layout.prop(self, "use_auto_increment")
        layout.prop(self, "use_clean_name")
        layout.prop(self, "output_subfolder")


class RENDER_PT_auto_render_name(bpy.types.Panel):
    bl_label = "Same Name Render"
    bl_idname = "RENDER_PT_auto_render_name"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "output"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        prefs = bpy.context.preferences.addons[__name__].preferences

        layout.prop(prefs, "use_auto_name")
        layout.prop(prefs, "use_auto_increment")

        is_video = context.scene.render.image_settings.file_format in _VIDEO_FORMATS
        row = layout.row()
        row.enabled = is_video
        row.prop(prefs, "use_clean_name")

        layout.prop(prefs, "output_subfolder")

        if not is_video and prefs.use_clean_name:
            layout.label(text="Switch to video format to use this option", icon='INFO')

        # Preview
        if prefs.use_auto_name and bpy.data.filepath:
            preview_base = _build_output_path(context.scene, preview=True)
            if preview_base:
                ext = _get_extension(context.scene)
                box = layout.box()
                box.label(text="Preview:", icon='INFO')
                if prefs.use_clean_name and is_video:
                    box.label(text=preview_base + ext)
                elif is_video:
                    box.label(text=preview_base + "_0001-0308" + ext)
                else:
                    box.label(text=preview_base + "_####" + ext)
        elif not bpy.data.filepath:
            layout.label(text="Save .blend file first", icon='ERROR')


def _get_extension(scene):
    """Get file extension based on current render format."""
    fmt = scene.render.image_settings.file_format
    ext_map = {
        'BMP': '.bmp',
        'IRIS': '.rgb',
        'PNG': '.png',
        'JPEG': '.jpg',
        'JPEG2000': '.jp2',
        'TARGA': '.tga',
        'TARGA_RAW': '.tga',
        'CINEON': '.cin',
        'DPX': '.dpx',
        'OPEN_EXR_MULTILAYER': '.exr',
        'OPEN_EXR': '.exr',
        'HDR': '.hdr',
        'TIFF': '.tif',
        'WEBP': '.webp',
        'AVI_JPEG': '.avi',
        'AVI_RAW': '.avi',
        'FFMPEG': '.mp4',
    }
    return ext_map.get(fmt, '.png')


def _is_video_format(scene):
    return scene.render.image_settings.file_format in _VIDEO_FORMATS


def _build_output_path(scene, preview=False):
    """Build the output path based on addon settings.
    
    If preview=True, returns the clean base name (without trailing separator).
    If preview=False, returns the path Blender should use (with trailing _).
    """
    blend_path = bpy.data.filepath
    if not blend_path:
        return None

    prefs = bpy.context.preferences.addons[__name__].preferences

    blend_dir = os.path.dirname(blend_path)
    blend_name = os.path.splitext(os.path.basename(blend_path))[0]

    # Output directory
    if prefs.output_subfolder:
        out_dir = os.path.join(blend_dir, prefs.output_subfolder)
    else:
        out_dir = blend_dir

    base_name = blend_name

    if prefs.use_auto_increment:
        os.makedirs(out_dir, exist_ok=True)
        existing = glob.glob(os.path.join(out_dir, f"{base_name}_v*"))
        max_version = 0
        pattern = re.compile(re.escape(base_name) + r"_v(\d{3})")
        for filepath in existing:
            filename = os.path.basename(filepath)
            match = pattern.match(filename)
            if match:
                v = int(match.group(1))
                if v > max_version:
                    max_version = v
        version = max_version + 1
        output_name = f"{base_name}_v{version:03d}"
    else:
        output_name = base_name

    if preview:
        return os.path.join(out_dir, output_name)

    # For actual render path: add trailing underscore as separator
    # Blender will append frame info after this
    output_path = os.path.join(out_dir, output_name + "_")
    return output_path


@persistent
def _on_render_init(scene):
    """Handler: runs before each render starts."""
    prefs = bpy.context.preferences.addons.get(__name__)
    if not prefs:
        return
    prefs = prefs.preferences

    if not prefs.use_auto_name:
        return

    if not bpy.data.filepath:
        return

    path = _build_output_path(scene)
    if path:
        out_dir = os.path.dirname(path)
        os.makedirs(out_dir, exist_ok=True)
        scene.render.filepath = path


@persistent
def _on_render_complete(scene):
    """Handler: runs after render finishes. Renames video to remove frame range."""
    prefs = bpy.context.preferences.addons.get(__name__)
    if not prefs:
        return
    prefs = prefs.preferences

    if not prefs.use_auto_name or not prefs.use_clean_name:
        return

    if not _is_video_format(scene):
        return

    if not bpy.data.filepath:
        return

    # Find the rendered file and rename it
    base_path = scene.render.filepath  # e.g. /path/to/name_v003_
    out_dir = os.path.dirname(base_path)
    base_filename = os.path.basename(base_path)  # e.g. name_v003_

    ext = _get_extension(scene)

    # Blender created: name_v003_0001-0308.mp4
    # We want: name_v003.mp4
    candidates = glob.glob(os.path.join(out_dir, f"{base_filename}*{ext}"))

    if candidates:
        rendered_file = max(candidates, key=os.path.getmtime)
        clean_name = base_filename.rstrip("_") + ext
        clean_path = os.path.join(out_dir, clean_name)

        # Don't overwrite existing file
        if os.path.exists(clean_path) and clean_path != rendered_file:
            return

        try:
            os.rename(rendered_file, clean_path)
        except OSError:
            pass


def register():
    bpy.utils.register_class(AutoRenderNamePreferences)
    bpy.utils.register_class(RENDER_PT_auto_render_name)
    bpy.app.handlers.render_init.append(_on_render_init)
    bpy.app.handlers.render_complete.append(_on_render_complete)


def unregister():
    if _on_render_complete in bpy.app.handlers.render_complete:
        bpy.app.handlers.render_complete.remove(_on_render_complete)
    if _on_render_init in bpy.app.handlers.render_init:
        bpy.app.handlers.render_init.remove(_on_render_init)
    bpy.utils.unregister_class(RENDER_PT_auto_render_name)
    bpy.utils.unregister_class(AutoRenderNamePreferences)


if __name__ == "__main__":
    register()
