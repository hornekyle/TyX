# Image viewing

Open an image through File → Open, Open Recent, the command line, or the Archive
contents panel. Images use normal read-only document tabs. Switching, reordering,
closing and splitting work as for PDF tabs. Opening or viewing an image never
changes its source bytes; editing and saving commands are disabled.

Supported extensions are PNG, JPEG (`.jpg`, `.jpeg`, `.jpe`), GIF, BMP/DIB, TIFF,
WebP, ICO, AVIF and SVG. Raster decoding uses Pillow; availability of individual
formats such as AVIF depends on the installed Pillow build. SVG uses python-typst
to compile a transparent vector PDF, then PyMuPDF displays its visible tiles. Both
packages are already TyX dependencies; no tksvg or CairoSVG package is required.
Raster viewing remains available if SVG dependencies are missing, and opening an
SVG explains what to install.

## View controls

The view's toolbar contains Reload, zoom and image dimensions alongside the
shared split, swap and close controls. Each split keeps independent zoom and
scroll positions while sharing the image snapshot and rendered tile cache.

- **Fit page:** fit the complete image inside the view.
- **Fit width / Fit height:** fit that dimension and scroll the other if needed.
- **Percentage:** type a number and press Enter. Values snap to 10% steps between
  10% and 1600%; the menu lists 70% through 130% in 10% steps.
- **Ctrl+wheel:** zoom in 10% steps. The bounding box changes immediately, and the
  image is rendered after 300 ms without another step.

At 100%, one raster image pixel occupies one canvas pixel. SVG dimensions use
Typst's intrinsic image size, converted to CSS pixels at 96 dpi. Physical units
such as inches therefore match their CSS pixel equivalents. The compiled vector
snapshot is rasterized anew at the selected scale. The mouse wheel and scrollbars pan enlarged images. Transparent areas
appear over a white/light-gray checkerboard.

## External updates and rendering

The source is checked about once per second and automatically reloaded when its
signature changes. Reload requests an immediate check. Local zoom choices remain
in place. If a file is temporarily missing or invalid during replacement, the
last valid snapshot remains available and an error appears in that view; a later
valid replacement clears the error.

Decoding and rendering run in a separate process. Only visible 512-pixel tiles
are sent to Tk, and the shared PNG cache is limited to 32 MiB and 128 tiles.
Zooming does not allocate an entire enlarged bitmap. Hidden views stop requesting
tiles. Raster sources are limited to 64 megapixels, source files to 256 MiB, and
SVG dimensions to one million units per axis.

JPEG EXIF orientation is respected. Animated images and multi-page TIFF files
show their first frame; the toolbar reports the frame count. Animation playback,
frame navigation and image editing are not provided in this version.

## SVG rendering

The original SVG bytes are supplied to python-typst as a virtual input file. Typst
interprets the SVG and compiles a naturally sized page with zero margins and no
background fill. The viewer retains that vector PDF for the file version and
renders only visible tiles through its existing PDF display engine. Zooming does
not recompile the SVG or allocate an entire enlarged image bitmap.

This gives SVG viewing the same SVG interpretation and font collection as TyX's
Typst rendering. Rendering follows Typst's SVG support; scripts and animation are
not executed. Self-contained SVGs are the most portable. External SVG resources
are not managed as additional watched files.

A valid file replacement compiles a new snapshot. A failed compilation preserves
the last valid view and displays the compiler diagnostic until the file is fixed.

References: [Typst image support](https://typst.app/docs/reference/visualize/image/)
and [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/).
