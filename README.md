![pytest](https://github.com/williamhunter/topy/actions/workflows/pytest.yml/badge.svg?branch=master)

# ToPy
<div align="center">
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/topy_logo3d.png" width="400">
</div>

ToPy is a lightweight topology optimization framework for Python that can solve
compliance (stiffness), mechanism synthesis and heat conduction problems in 2D and 3D.
Please refer to the [ToPy Wiki](https://github.com/williamhunter/topy/wiki) for further information.

## Example of a ToPy result
An [example TPD file and solution/result](https://github.com/williamhunter/ToPy/wiki/Examples-of-ToPy-results)

## Installation
ToPy requires Python 3.11 or newer. Its dependencies (NumPy, SciPy, matplotlib, ContourPy, SymPy and
PyVTK) are installed automatically:

```bash
$ pip install topology-optimization
```

**NOTE**: The package is called `topology-optimization`, but you still use `import topy` in Python. The `topy` package on
PyPI is a different project.

To get the latest version from GitHub, including the examples, do this instead:

```bash
$ git clone https://github.com/williamhunter/topy.git
$ cd topy
$ pip install .
```

See the [INSTALL](https://github.com/williamhunter/topy/blob/master/INSTALL.md) file for more detail, including how to use
a virtual environment.

### ToPy and Python 2
ToPy is fairly old. I started working on it in 2005 and finished it around 2009, so it was written for Python 2 and
Pysparse. The latest version uses SciPy instead of Pysparse and no longer works with Python 2. If you still need
Python 2, use the [0.4.1 release](https://github.com/williamhunter/topy/releases/tag/0.4.1) with the Anaconda Python
distribution.

## Getting started
The main class of **ToPy** is 'Topology'. It defines the main constraints,
grid and parameters of optimization -- but you don't really have to bother
yourself with this if you just want to get some results.

### There are two ways of defining a problem
1. **TPD file**: You define the problem with keywords
(see [Help](https://github.com/williamhunter/topy/wiki/Help)) in a simple text file and solve via the command line. The text file must have the extension `.tpd`
2. **Config dictionary**: This is similar to the TPD file approach, however,
you define the problem directly in a Python file; it's very useful if you want to
experiment and don't want to keep making changes to a text file.
You can later save the Config keywords to a TPD file.

### TPD (**T**oPy **P**roblem **D**efinition) file
There is a minimal set of parameters which is required for successful definition of a ToPy problem:
```
PROB_TYPE  : comp
PROB_NAME  : mbb_beam_minimal
ETA        : 0.5
DOF_PN     : 2
VOL_FRAC   : 0.5
FILT_RAD   : 1.5
P_FAC      : 3
ELEM_K     : Q4
NUM_ELEM_X : 60
NUM_ELEM_Y : 20
NUM_ELEM_Z : 0
NUM_ITER   : 10
FXTR_NODE_X: 1|21
FXTR_NODE_Y: 1281
LOAD_NODE_Y: 1
LOAD_VALU_Y: -1
```
This is also the file [minimal.tpd](https://github.com/williamhunter/topy/blob/master/templates/minimal.tpd). All the keywords are explained in
[template.tpd](https://github.com/williamhunter/topy/blob/master/docs/template.tpd). Separate multiple values with semicolons, not commas or spaces.

The loads and supports are at nodes, so you need their numbers. Save the starting grid as a `.msh` file and open it in
[Gmsh](https://gmsh.info), where you can turn on the node and element numbers under _Tools > Options > Mesh_:

```python
import topy

topy.create_grid_msh('my_grid', 60, 20)  # NUM_ELEM_X and NUM_ELEM_Y, and NUM_ELEM_Z if 3D
```

When the TPD file is defined, then the rest is simple:

```python
from topy import Topology

topology = Topology()
topology.load_tpd_file('file.tpd')
```

### Config dictionary
First you have to define a config dictionary (note the similarity with a TPD
file, especially the keywords):

```Python
config = {
     'DOF_PN': 2,
     'ELEM_K': 'Q4',
     'ETA': '0.5',
     'FILT_RAD': 1.5,
     'FXTR_NODE_X': range(1, 22),
     'FXTR_NODE_Y': 1281,
     'LOAD_NODE_Y': 1,
     'LOAD_VALU_Y': -1,
     'NUM_ELEM_X': 60,
     'NUM_ELEM_Y': 20,
     'NUM_ELEM_Z': 0,
     'NUM_ITER': 94,
     'PROB_NAME': 'beam_2d_reci',
     'PROB_TYPE': 'comp',
     'P_FAC': 3.0,
     'VOL_FRAC': 0.5
}
```
The requirements are the same as for the TPD file.

```Python
topology = Topology(config=config)
```
### Optimization (solving the problem)

You can use the command line solution:

```bash
$ python topy/scripts/optimise.py <filename>.tpd
```

Or you can use a Python script:

```Python
import topy

config = {...}
t = topy.Topology(config)
t.set_top_params()
topy.optimise(t)
```

### Visualization (seeing the result)
ToPy saves the result of each iteration in the `iterations` folder, as a `.png` image for 2D problems or as a `.vtk`
file for 3D. The VTK files can be viewed with Mayavi or ParaView. The functions that create the files are in the module
`topy.visualisation`.

For 2D problems, the outline of the final result is also saved as a `.dxf` file, which you can open in a CAD package.
Each element is 1 unit in size. Use `create_2d_dxf` if you want another size, for example 5 units:

```Python
topy.create_2d_dxf(t.desvars, prefix='my_beam', iternum=t.itercount, time='none', scale=5)
```

For 3D problems, the surface of the final result is also saved as a `.3mf` file, for 3D printing or to open in a CAD
package. It consists of triangles, it is not a model with smooth faces that you can edit. Each element is 1 mm in size. Use `create_3d_surface` if you want another
size, or an STL file (which has no units):

```Python
topy.create_3d_surface(t.desvars, prefix='my_part', iternum=t.itercount, time='none', filetype='stl', scale=5)
```

Add `smooth=10` to smooth the surface. This makes members thinner, and those that are one element thick may almost disappear.

The outline and the surface don't follow the edges of the elements, so their volume differs from the `VOL_FRAC` that you
specified, especially if members are only a few elements thick. ToPy prints the volume fractions when it is done, for
example `Volume fraction: 0.150 specified, 0.150 elements, 0.134 surface`. `create_2d_dxf` and `create_3d_surface` also
return this value.

The mesh of the final result, 2D and 3D, is also saved as a `.msh` file, which you can open in [Gmsh](https://gmsh.info).
It has all the elements with their densities, in two physical groups: `solid` (a density of 0.5 and higher) and `void`.
Use `create_msh` if you want another element size:

```Python
topy.create_msh(t.desvars, prefix='my_beam', iternum=t.itercount, time='none', scale=5)
```

You can animate the PNG images with
the [convert](https://www.imagemagick.org/script/convert.php) tool.

```bash
convert -delay 35 *.png anim.gif
```

<div align="left">
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/beam_2d_reci_gsf.gif" width=40%>
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/inverter_2d_eta03.gif" width=30%>
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/t-piece_2d_Q4_eta04_gsf.gif" width=20%>
</div>

## Tutorials
[Tutorials](https://github.com/williamhunter/topy/wiki/Tutorials)

## How to cite ToPy
If you've used ToPy in your research work or find it useful in any way, please consider to cite:
```
@misc{Hunter2007william,
  author = {Hunter, William and others},
  title = {ToPy - Topology optimization with Python},
  year = {2017},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/williamhunter/topy}},
  }
```
