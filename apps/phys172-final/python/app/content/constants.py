"""Physical constants shared by generators AND solvers (data only: no functions, no imports of app code).

The values follow Matter & Interactions 5e's rounded constants, which is what the course uses. There is no formula
sheet on the PHYS 172 final: a stem gives anything the student is not expected to know (for example a moment of
inertia), so every stem must also state the numbers it needs, g included.
"""
G = 6.7e-11        # N m^2 / kg^2, gravitational constant
k = 9e9            # N m^2 / C^2, 1/(4 pi eps0)
c = 3e8            # m/s
e = 1.6e-19        # C, proton charge
m_e = 9e-31        # kg
m_p = 1.7e-27      # kg
k_B = 1.4e-23      # J/K
N_A = 6.02e23      # 1/mol
eV = 1.6e-19       # J

# Gravitational field near Earth's surface: the Practice Final states g = 10 m/s^2 in its stems, so that is the
# default. Past finals also use 9.8 m/s^2. A stem always says which value it uses.
G_FIELD = 10.0
G_SURFACE = (10.0, 9.8)
