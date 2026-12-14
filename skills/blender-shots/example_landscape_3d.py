import sys; sys.path.insert(0, sys.argv[sys.argv.index("--bkit") + 1])
import bkit, bpy, numpy as np, math

T = bkit.setup()
N = 140
xs = np.linspace(-1.6, 1.6, N)
X, Y = np.meshgrid(xs, xs)
MU = [(-0.6, 0.6), (0.6, -0.6)]

def density(sig):
    s2 = 0.18**2 + sig**2
    z = sum(np.exp(-((X-mx)**2 + (Y-my)**2) / (2*s2)) for mx, my in MU) / (2*math.pi*s2) / 2
    return z

def height(sig):
    return 1.6 * density(sig) / density(0.0).max() ** 0.55 / 2.2

# grid mesh
verts = [(float(x), float(y), 0.0) for y in xs for x in xs]
faces = [(j*N+i, j*N+i+1, (j+1)*N+i+1, (j+1)*N+i) for j in range(N-1) for i in range(N-1)]
me = bpy.data.meshes.new("land"); me.from_pydata(verts, [], faces); me.update()
for p in me.polygons: p.use_smooth = True
land = bpy.data.objects.new("land", me); bpy.context.scene.collection.objects.link(land)
land.data.materials.append(bkit.material("land", "blue", roughness=0.5, coat=0.3))

# balls
rng = np.random.default_rng(1)
P = rng.normal(0, 0.7, (90, 2))
ball_mat = bkit.material("ball", "yellow", roughness=0.25, emission=0.6)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, segments=16, ring_count=8)
proto = bpy.context.active_object; proto.data.materials.append(ball_mat)
balls = [proto] + [bpy.data.objects.new(f"b{i}", proto.data) for i in range(1, len(P))]
for b in balls[1:]: bpy.context.scene.collection.objects.link(b)

def sig_at(t):
    a, b = T.t(1, 0.0), T.t(1, 0.85)
    u = min(max((t - a) / (b - a), 0), 1); u = u*u*(3-2*u)
    return 0.01 * (60 ** u)  # 0.01 -> 0.6

def z_at(x, y, sig):
    s2 = 0.18**2 + sig**2
    d = sum(math.exp(-((x-mx)**2 + (y-my)**2)/(2*s2)) for mx, my in MU) / (2*math.pi*s2) / 2
    return 1.6 * d / density(0.0).max() ** 0.55 / 2.2

state = {"P": P.copy(), "last": None}
def update(frame, t):
    sig = sig_at(t)
    Z = height(sig).ravel()
    co = np.array(verts, dtype=np.float32); co[:, 2] = Z
    me.vertices.foreach_set("co", co.ravel()); me.update()
    # balls jostle with the noise level
    jit = rng.normal(0, 0.004 + 0.02 * sig, state["P"].shape)
    state["P"] = np.clip(state["P"] + jit, -1.5, 1.5)
    for b, (x, y) in zip(balls, state["P"]):
        b.location = (x, y, z_at(x, y, sig) + 0.035)

bkit.on_frame(update)
bkit.three_point_lights()
cam, tgt = bkit.camera((0, -4.6, 3.0), target=(0, 0, 0.25), lens=40)
bkit.key(cam, 1, location=(-1.2, -4.4, 3.0))
bkit.key(cam, T.n_frames, location=(1.4, -4.3, 2.6))
bkit.render()
