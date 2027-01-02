# Ply Viewer

A small Mac app that opens any `.ply` point cloud or mesh. Everything runs on this Mac, with nothing downloaded or uploaded.

- `viewer.html` reads and draws the file (plain WebGL, no libraries). `main.swift` is the Mac window around it.
- `./build.sh` builds `~/Applications/Ply Viewer.app`. `./build.sh --default` also makes it open every `.ply`.
- To go back to Preview: right-click a `.ply` in Finder, Get Info, Open with, Preview, Change All.

Drag to turn, right-drag to move, scroll to zoom, double-click to focus on a spot. Keys: arrows, `+`, `-`, `1` `2` `3` colouring, `m` measure, `r` reset.
Measurements are in the file's own units, which are only metres if the file was made to scale.
Gaussian splat files open as coloured points, not as rendered splats.
