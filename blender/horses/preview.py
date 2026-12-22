import bpy, os, sys, math
import studio
S = os.environ['SW']


def run(argv, a, arm, rig):
    H = a.p['H']; cam = studio.setup(res=(700, 600)); n = argv[0]
    c = (0, -.2 * H, 1.08 * H); e = (0, -a.headpt(.42)[0] * H, a.headpt(.42)[1] * H)
    if 'anim' in argv:
        ps = []; names = argv[argv.index('anim') + 1].split(',')
        for nm in names:
            act = bpy.data.actions[nm]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; L = act.frame_end
            for i in range(6):
                bpy.context.scene.frame_set(int(L * i / 6)); p = f'{S}/a_{n}_{nm}_{i}.png'; bpy.context.scene.render.resolution_x = 460; bpy.context.scene.render.resolution_y = 380
                studio.shot(cam, p, c, 90, 3, 6.6 * H); ps.append(p)
        studio.sheet(ps, f'{S}/anim_{n}_{names[0]}.png', 6)
        return
    ps = []
    for i, v in enumerate([(c, 90, 3, 6.4 * H, 70), (c, 35, 8, 6.4 * H, 70), (e, 70, 3, 2.6 * H, 85), (e, 25, 3, 2.6 * H, 85), (c, 200, 8, 6.4 * H, 70), (c, 270, 5, 6.4 * H, 70)]):
        p = f'{S}/p_{n}_{i}.png'; studio.shot(cam, p, *v); ps.append(p)
    studio.sheet(ps, f'{S}/prev_{n}.png', 3)
