# Various ToPy examples

Each `.tpd` file (ToPy Problem Definition) is a problem that you can solve. Open a
terminal in the folder of the example, and type:

	python -m topy <filename>.tpd

The results are saved in a new folder named `iterations`.

The 'mbb_beam' directory is probably the best place to start experimenting. Most of
the 3D examples have many elements, and some take hours to solve.

# Animations
All 3D animations were created with the help of *ParaView 3* and *ImageMagick*. In *ParaView*, save the animation as a sequence of PNGs, or directly as an AVI (produces larger files). *gifsicle* is another option to produce GIFs from stills.

I found the least painful way to get animations to be via *convert* (or *gifsicle*).

## GIFs
Create with: *ImageMagick's convert*, a command-line tool.

View with: Just about any web browser should display GIFs without any problem.

A typical command:

	convert -delay 35 *.png anim.gif
	
This will convert all the PNGs in the folder into a single GIF.
