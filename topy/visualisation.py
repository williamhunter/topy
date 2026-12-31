"""
# =============================================================================
# Functions in order to visualise 2D and 3D NumPy arrays.
# =============================================================================
"""
import os
import sys
from datetime import datetime

from contourpy import contour_generator
from numpy import arange, asarray, column_stack, full, hstack, indices, pad, roll, savetxt, where
from pyvtk import CellData, LookupTable, Scalars, UnstructuredGrid, VtkData

# Instruct matplotlib to use the 'Agg' if no display was detected, as matplotlib uses a GUI by default.
#   From: https://stackoverflow.com/a/8258144/9954163.
if not os.environ.get("DISPLAY"):
    import matplotlib
    matplotlib.use('Agg')
from pylab import axis, close, cm, figure, imshow, savefig, title

__all__ = ['create_2d_imag', 'create_2d_dxf', 'create_3d_geom', 'node_nums_2d', 'node_nums_3d',
'create_2d_msh','create_3d_msh', 'create_msh']

def create_2d_imag(x, **kwargs):
    """
    Create an image from a 2D NumPy array (using Matplotlib commands).

    Takes a 2D array as argument and saves it as an image. Each value in the
    array is represented by a square and the 'transparency' of each square
    is determined by the value of the array entry, which must vary between 0.0
    and 1.0. A 'dd-mm-yyyy-HHhMM' timestamp is automatically added to the
    filename unless the function is called with the time='none' keyword
    argument. Default image type is PNG, other types as per Matplotlib.

    INPUTS:
        x -- M-by-N array (rows x columns)

    OUTPUTS:
        <filename>.png

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_2d'.
        filetype -- The visualisation file type, see above.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.
        title -- Plot title, useful for iteration info.

    EXAMPLES:
        >>> create_2d_imag(x, iternum=12, prefix='mbb_beam')
        >>> create_2d_imag(x)
        >>> create_2d_imag(x, prefix='test', filetype='pdf', time='none')

    """
    # ====================================
    # === Start of Matplotlib commands ===
    # ====================================
    # x = flipud(x) #  Check your matplotlibrc file; might plot upside-down...
    figure() # open a figure
    if 'title' in kwargs:
        title(kwargs['title'])
        imshow(-x, cmap=cm.gray, aspect='equal', interpolation='nearest')
    imshow(-x, cmap=cm.gray, aspect='equal', interpolation='nearest')
    axis('off')
    # ==================================
    # === End of Matplotlib commands ===
    # ==================================

    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_2d', 'nin', '_' + _timestamp(), 'png']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the domain as image:
    savefig(fname, bbox_inches='tight')
    close() # close the figure

def create_2d_dxf(x, **kwargs):
    """
    Create a DXF file with the outline of a 2D NumPy array, for use in CAD.

    Takes a 2D array as argument and saves the outline of the solid region, and
    of the holes in it, as closed polylines. The outline is smooth, i.e., it
    does not follow the edges of the elements, thus small details (about one
    element in size) may disappear. The upper left corner of the domain is at
    (0, 0), as for 'create_2d_msh', and each element is a 1x1 square, unless the
    'scale' keyword argument is used. DXF files of this version (R12) have no
    units. A 'dd-mm-yyyy-HHhMM' timestamp is automatically added to the filename
    unless the function is called with the time='none' keyword argument.

    INPUTS:
        x -- M-by-N array (rows x columns)

    OUTPUTS:
        <filename>.dxf

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_2d'.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.
        dir -- The directory in which to save the file.
        scale -- The size of an element; default is 1.

    EXAMPLES:
        >>> create_2d_dxf(x, iternum=12, prefix='mbb_beam')
        >>> create_2d_dxf(x, prefix='test', time='none', scale=5)

    """
    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_2d', 'nin', '_' + _timestamp(), 'dxf']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the outline:
    scale = kwargs.get('scale', 1)
    _write_dxf([loop * scale for loop in _outline_2d(x)], fname)

def create_3d_geom(x, **kwargs):
    """
    Create 3D geometry from a 3D NumPy array.

    Takes a 3D array as argument and saves it as geometry. Each value in the
    array is represented by a 1x1x1 cube and the colour of each cube is
    determined by the value of the array entry, which must vary between 0.0 and
    1.0. Array entries with values below THRESHOLD are culled from the geometry
    (see source for details). A 'dd-mm-yyyy-HHhMM' timestamp is automatically
    added to the filename unless the function is called with the time='none'
    keyword argument. Default, and only file type, is legacy VTK unstructured
    grid file ('vtk' extension); it does not have to be specified.

    INPUTS:
        x -- K-by-M-by-N array (depth x rows x columns)

    OUTPUTS:
        <filename>.<type>

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_3d'.
        filetype -- The visualisation file type, see above.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.

    EXAMPLES:
        >>> create_3d_geom(x, iternum=12, prefix='mbb_beam')
        >>> create_3d_geom(x)
        >>> create_3d_geom(x, time='none')

    """
    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_3d', 'nin', '_' + _timestamp(), 'vtk']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the domain as geometry:
    _write_geom(x, fname)

def create_2d_msh(nelx, nely, fname):
    """
    Create a 2d Gmsh MSH ASCII file by specifying the number of elements in the
    X and Y direction. View the resultant file with Gmsh.

    INPUTS:
        nelx -- The number of elements in the x direction.
        nely -- The number of elements in the y direction.
        fname -- The file name (a string) of the Gmsh MSH output file.

    OUTPUTS:
        <filename>.msh

    EXAMPLES:
        >>> create_2d_msh(4, 7, 'my2dmesh') # creates 'my2dmesh.msh'

    """
    # Gmsh strings for MSH file
    MSH_header = '$MeshFormat\n2.2 0 8\n$EndMeshFormat\n'
    MSH_nodes = ['$Nodes\n', '$EndNodes\n']
    MSH_elements = ['$Elements\n', '$EndElements\n']

    # Total number of nodes in mesh
    nnodes = (nelx + 1) * (nely + 1)
    # x and y coordinates of elements
    xcoords = arange(nelx + 1)
    ycoords = - arange(nely + 1)
    # Total number of elements
    nelms = nelx * nely

    # Open, write and close the MSH file
    with open(fname + '.msh', 'w') as outputfile:
        # MSH header
        outputfile.write(MSH_header)
        # MSH nodes
        outputfile.write(MSH_nodes[0])
        outputfile.write(str(nnodes)+'\n')
        nodenum = 1
        for x in xcoords:
            for y in ycoords:
                outputfile.write(str(nodenum))
                outputfile.write(' ' + str(x) + ' ' + str(y) + ' 0' + '\n')
                nodenum = nodenum + 1
        outputfile.write(MSH_nodes[1])
        # MSH elements
        outputfile.write(MSH_elements[0])
        outputfile.write(str(nelms)+'\n')
        # elm-number elm-type number-of-tags < tag > ... node-number-list
        for elem in arange(1, nelms + 1):
            outputfile.write(str(elem) + ' 3 0 ') # 3 is a 4-node quadrangle
            nn = node_nums_2d(nelx, nely, elem)
            outputfile.write(str(nn[0]) + ' ' + str(nn[1]) + ' ' + str(nn[3]) + ' ' + str(nn[2]) + '\n')
        outputfile.write(MSH_elements[1])

def create_3d_msh(nelx, nely, nelz, fname):
    """
    Create a 3d Gmsh MSH ASCII file by specifying the number of elements in the
    X, Y and Z direction. View the resultant file with Gmsh.

    INPUTS:
        nelx -- The number of elements in the x direction.
        nely -- The number of elements in the y direction.
        nelz -- The number of elements in the z direction.
        fname -- The file name (a string) of the Gmsh MSH output file.

    OUTPUTS:
        <filename>.msh

    EXAMPLES:
        >>> create_3d_msh(4, 5, 6, 'my3dmesh') # creates 'my3dmesh.msh'

    """
    # Gmsh strings for MSH file
    MSH_header = '$MeshFormat\n2.2 0 8\n$EndMeshFormat\n'
    MSH_nodes = ['$Nodes\n', '$EndNodes\n']
    MSH_elements = ['$Elements\n', '$EndElements\n']

    # Total number of nodes in mesh
    nnodes = (nelx + 1) * (nely + 1) * (nelz + 1)
    # x, y and z coordinates of elements
    xcoords = arange(nelx + 1)
    ycoords = - arange(nely + 1)
    zcoords = arange(nelz + 1)
    # Total number of elements
    nelms = nelx * nely * nelz

    # Open, write and close the MSH file
    with open(fname + '.msh', 'w') as outputfile:
        # MSH header
        outputfile.write(MSH_header)
        # MSH nodes
        outputfile.write(MSH_nodes[0])
        outputfile.write(str(nnodes) + '\n')
        nodenum = 1
        for z in zcoords:
            for x in xcoords:
                for y in ycoords:
                    outputfile.write(str(nodenum))
                    outputfile.write(' ' + str(x) + ' ' + str(y) + ' ' + str(z) + '\n')
                    nodenum = nodenum + 1
        outputfile.write(MSH_nodes[1])
        # MSH elements
        outputfile.write(MSH_elements[0])
        outputfile.write(str(nelms)+'\n')
        # elm-number elm-type number-of-tags < tag > ... node-number-list
        for elem in arange(1, nelms + 1):
            outputfile.write(str(elem) + ' 5 0 ') # 5 is a 8-node hexahedron
            nn = node_nums_3d(nelx, nely, nelz, elem)
            outputfile.write(str(nn[0]) + ' ' + str(nn[1]) + ' ' + str(nn[3]) + ' ' + str(nn[2]) + ' ' + \
                             str(nn[4]) + ' ' + str(nn[5]) + ' ' + str(nn[7]) + ' ' + str(nn[6]) + '\n')
        outputfile.write(MSH_elements[1])

def create_msh(x, **kwargs):
    """
    Create a Gmsh MSH file of a 2D or 3D NumPy array, with the densities.

    Takes a 2D or 3D array as argument and saves the whole mesh, i.e., all the
    elements, also those without material. The elements are in two physical
    groups, 'solid' (a density of 0.5 and higher) and 'void', and the density of
    each element is saved as well. Nodes and elements are numbered as in ToPy,
    see 'node_nums_2d' and 'node_nums_3d'. Each element is a 1x1 square or 1x1x1
    cube, unless the 'scale' keyword argument is used. The file type is MSH 2.2
    (ASCII). A 'dd-mm-yyyy-HHhMM' timestamp is automatically added to the
    filename unless the function is called with the time='none' keyword argument.

    INPUTS:
        x -- M-by-N array (rows x columns) or
             K-by-M-by-N array (depth x rows x columns)

    OUTPUTS:
        <filename>.msh

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_2d'
                  or 'topy_3d'.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.
        dir -- The directory in which to save the file.
        scale -- The size of an element; default is 1.

    EXAMPLES:
        >>> create_msh(x, iternum=12, prefix='mbb_beam')
        >>> create_msh(x, prefix='test', time='none', scale=5)

    """
    x = asarray(x, dtype=float)
    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_%dd' % x.ndim, 'nin', '_' + _timestamp(), 'msh']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the mesh:
    _write_msh(x, fname, kwargs.get('scale', 1))

def node_nums_2d(nelx, nely, en):
    """
    Return the node numbers of an element in 2D space as an array given the
    domain's dimensions and the element's number (en). Numbering starts at one,
    then column-wise from top left corner in the negative y-axis direction.
    See 4-element example below:

    Y
    |
    +---X

    1---4---7---
    | 1 | 3 |
    2---5---8---
    | 2 | 4 |
    3---6---9---
    |   |   |

    EXAMPLES:
        >>> _node_nums_2d(2, 2, 4)
        array([5, 6, 8, 9])

    """
    if en > nelx * nely:
        raise Exception('Mesh does not contain specified element number.')
    inn = asarray([0, 1, nely + 1, nely + 2]) #  initial node numbers
    nn = inn + (en + (en - 1) // nely) #  the element's node numbers
    return nn

def node_nums_3d(nelx, nely, nelz, en):
    """
    Return the node numbers of an element in 3D space as an array given the
    domain's dimensions and the element's number (en). Numbering starts at one,
    then columnwise from top left corner in the negative y-axis direction
    (z-axis points out of the screen). See 2-element example below:

       Y
       |
       +---X
      /
     Z

        1---3---5
       /|  /|  /|
      / 2-/-4-/-6
     7-/-9-/-11/
     |/  |/  |/
     8---10--12

    EXAMPLES:
        >>> node_nums_3d(4, 3, 2, 17)
        array([26, 27, 30, 31, 46, 47, 50, 51])
        >>> node_nums_3d(2,1,1,2)
        array([ 3,  4,  5,  6,  9, 10, 11, 12])
    """
    xygridsize = nelx * nely
    if en > nelx * nely * nelz:
        raise Exception('Mesh does not contain specified element number.')
    pen = en % (xygridsize) #  projected element number on rearmost face
    if pen == 0:
        pen = xygridsize

    nnzero = node_nums_2d(nelx, nely, pen) #  node numbers at rearmost face
    zinc = (en - 1) // xygridsize * (nelx + 1) * (nely + 1)
    nnr = nnzero + zinc
    nnf = nnr + (nelx + 1) * (nely + 1)
    nn = hstack( (nnr, nnf) )
    return nn

# =====================================
# === Private functions and helpers ===
# =====================================
def _change_fname(fd, kwargs):
    # Default file name:
    filename = fd['dflt_prefix'] + '_' + fd['dflt_iternum'] + \
    fd['dflt_timestamp'] + '.' + fd['dflt_filetype']

    # This is not pretty but it works...
    if 'prefix' in kwargs:
        filename = filename.replace(fd['dflt_prefix'], kwargs['prefix'])
    if 'iternum' in kwargs:
        fixed_iternum = _fixiternum(str(kwargs['iternum']))
        filename = filename.replace(fd['dflt_iternum'], fixed_iternum)
    if 'filetype' in kwargs:
        ftype = kwargs['filetype']
        filename = filename.replace(fd['dflt_filetype'], ftype)
    if 'time' in kwargs:
        filename = filename.replace(fd['dflt_timestamp'], '')
    if 'dir' in kwargs:
        dir = kwargs['dir']
        if not  dir[-1] == '/':
            dir = dir + '/'
        filename = dir + filename

    return filename

def _write_geom(x, fname):
    '''
    Determines what geometry format (file type) to create.
    '''
    if fname.endswith('vtk', -3):
        _write_legacy_vtu(x, fname)
    else:
        print('Other file formats not implemented, only legacy VTK.')
        #_write_vrml2(x, fname) # future

def _write_legacy_vtu(x, fname):
    """
    Write a legacy VTK unstructured grid file.

    """
    # Lower bound value used for pixel/voxel culling, any value below this
    # value won't be plotted. Should be same as VOID's value in 'topology.py'.
    THRESHOLD = 0.001

    # Voxel local points relative to its centre of geometry:
    voxel_local_points = asarray([[-1,-1,-1],[ 1,-1,-1],[-1, 1,-1],[ 1, 1,-1],
                                [-1,-1, 1],[ 1,-1, 1],[-1, 1, 1],[ 1, 1, 1]])\
                                  * 0.5 # scaling
    # Voxel world points:
    points = []
    # Culled input array -- as list:
    xculled = []

    try:
        depth, rows, columns = x.shape
    except ValueError:
        sys.exit('Array dimensions not equal to 3, possibly 2-dimensional.\n')

    for i in range(depth):
        for j in range(rows):
            for k in range(columns):
                if x[i,j,k] > THRESHOLD:
                    xculled.append(x[i,j,k])
                    points += (voxel_local_points + [i,j,k]).tolist()

    voxels = arange(len(points)).reshape(len(xculled), 8).tolist()
    topology = UnstructuredGrid(points, voxel = voxels)
    file_header = \
    'ToPy data, created '\
    + str(datetime.now()).rsplit('.')[0]
    scalars = CellData(Scalars(xculled, name='Densities', lookup_table =\
    'default'))
    vtk = VtkData(topology, file_header, scalars)
    vtk.tofile(fname, 'binary')

def _outline_2d(x):
    """
    Return a list with the closed outlines, each an array of (x, y) points, of
    the regions with a density of 0.5 and higher.

    """
    # The density at each node is the average of the elements around it. Repeat
    # the elements at the edge, so that the outline includes the domain's edge:
    x = pad(asarray(x, dtype=float), 1, mode='edge')
    nodes = (x[:-1, :-1] + x[1:, :-1] + x[:-1, 1:] + x[1:, 1:]) / 4
    # The densities are never higher than 1, thus 2 for the upper level:
    regions = contour_generator(z=nodes, fill_type='OuterOffset').filled(0.5, 2)
    outlines = []
    for points, offsets in zip(*regions):
        for start, end in zip(offsets[:-1], offsets[1:]):
            # Last point is the same as the first, positive Y is up:
            loop = points[start:end - 1] * (1, -1) + 0.0
            # Remove points along straight lines:
            a = loop - roll(loop, 1, axis=0)
            b = roll(loop, -1, axis=0) - loop
            loop = loop[abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > 1e-9]
            if len(loop) > 2:
                outlines.append(loop)
    return outlines

def _write_dxf(loops, fname):
    """
    Write closed polylines to a DXF file (R12, which most CAD packages read).

    """
    # A DXF file consists of pairs of lines, a group code and its value:
    dxf = [(0, 'SECTION'), (2, 'HEADER'), (9, '$ACADVER'), (1, 'AC1009'),
           (0, 'ENDSEC'), (0, 'SECTION'), (2, 'ENTITIES')]
    for loop in loops:
        # 8 = layer, 66 = vertices follow, 70 = closed polyline
        dxf += [(0, 'POLYLINE'), (8, '0'), (66, 1), (10, 0.0), (20, 0.0),
                (30, 0.0), (70, 1)]
        for x, y in loop:
            dxf += [(0, 'VERTEX'), (8, '0'), (10, '%.6f' % x),
                    (20, '%.6f' % y), (30, 0.0)]
        dxf += [(0, 'SEQEND'), (8, '0')]
    dxf += [(0, 'ENDSEC'), (0, 'EOF')]
    with open(fname, 'w') as f:
        f.writelines('%s\n%s\n' % pair for pair in dxf)

def _write_msh(x, fname, scale):
    """
    Write all the elements and their densities to a Gmsh MSH file (version 2.2).

    """
    dim = x.ndim
    if dim == 2:
        x = x[None]  # one layer of elements
    nelz, nely, nelx = x.shape
    # Nodes and elements are numbered along Y (downwards), then X, then Z:
    k, i, j = indices((nelz + 1 if dim == 3 else 1, nelx + 1, nely + 1)).reshape(3, -1)
    nodes = column_stack([arange(1, k.size + 1), i * scale, -j * scale + 0.0, k * scale])
    k, i, j = indices((nelz, nelx, nely)).reshape(3, -1)
    layer = (nelx + 1) * (nely + 1) #  number of nodes in the X-Y plane
    first = k * layer + i * (nely + 1) + j + 1 #  upper left node
    corners = [first, first + 1, first + nely + 2, first + nely + 1]
    if dim == 3:
        corners += [corner + layer for corner in corners]
    density = x[k, j, i]
    nums = arange(1, density.size + 1)
    group = where(density >= 0.5, 1, 2)
    # Element type (3 = quadrangle, 5 = hexahedron), number of tags, and the
    # tags, which are the physical group and the geometrical entity:
    etype = full(nums.size, 3 if dim == 2 else 5)
    elems = column_stack([nums, etype, full(nums.size, 2), group, group] + corners)
    with open(fname, 'w') as f:
        f.write('$MeshFormat\n2.2 0 8\n$EndMeshFormat\n')
        f.write('$PhysicalNames\n2\n%d 1 "solid"\n%d 2 "void"\n$EndPhysicalNames\n'
                % (dim, dim))
        f.write('$Nodes\n%d\n' % len(nodes))
        savetxt(f, nodes, fmt='%d %.10g %.10g %.10g')
        f.write('$EndNodes\n$Elements\n%d\n' % len(elems))
        savetxt(f, elems, fmt='%d')
        # One string (name), one real (time) and three integers (time step,
        # values per element and number of elements):
        f.write('$EndElements\n$ElementData\n1\n"Density"\n1\n0.0\n3\n0\n1\n%d\n'
                % len(elems))
        savetxt(f, column_stack([nums, density]), fmt='%d %.6g')
        f.write('$EndElementData\n')

def _timestamp():
    """
    Create and return a timestamp string.

    """
    now = datetime.now()
    day = _fixstring(str(now.day))
    month = _fixstring(str(now.month))
    year = str(now.year)
    hour = _fixstring(str(now.hour))
    minute = _fixstring(str(now.minute))
    ts = day + '-' + month + '-' + year + '-' + hour + 'h' + minute
    return ts

def _fixstring(s):
    """
    Fix the string by adding a zero in front if single digit number.

    """
    if len(s) == 1:
        s = '0' + s
    return s

def _fixiternum(s):
    """
    Fix the string by adding a zero in front if double digit number, and two
    zeros if single digit number.

    """
    if len(s) == 2:
        s = '0' + s
    elif len(s) == 1:
        s = '00' + s
    return s

# EOF visualisation.py
