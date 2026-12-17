import math

def volume_cube(side):
    return side ** 3

def volume_cuboid(length, width, height):
    return length * width * height

def volume_sphere(radius):
    return (4 / 3) * math.pi * (radius ** 3)

def volume_cylinder(radius, height):
    return math.pi * (radius ** 2) * height

def volume_cone(radius, height):
    return (1 / 3) * math.pi * (radius ** 2) * height