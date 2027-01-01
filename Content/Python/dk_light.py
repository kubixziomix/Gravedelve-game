"""Lighting, calibrated for the FPP camera and the separate title camera."""
import unreal as u
def grade(camera,title=False):
    if not camera:return
    settings=u.PostProcessSettings()
    def prop(name,value):
        settings.set_editor_property('override_'+name,True)
        settings.set_editor_property(name,value)
    for k,v in dict(
        reflection_method=u.ReflectionMethod.SCREEN_SPACE,
        screen_space_reflection_intensity=83.,screen_space_reflection_quality=88.,
        screen_space_reflection_max_roughness=.63,
        ambient_occlusion_intensity=.89,ambient_occlusion_power=1.28,
        ambient_occlusion_radius_in_ws=True,ambient_occlusion_radius=68.,
        ambient_occlusion_fade_distance=6900.,ambient_occlusion_fade_radius=1270.,
        ambient_occlusion_quality=94.,ambient_occlusion_bias=2.2,
        bloom_intensity=.59 if title else .39,bloom_threshold=1.14,
        depth_of_field_focal_distance=615. if title else 550.,
        depth_of_field_fstop=2.8 if title else 12.,
        depth_of_field_depth_blur_amount=.031 if title else .077,
        depth_of_field_depth_blur_radius=1.9 if title else 1.15,
        vignette_intensity=.36 if title else .243,
        color_contrast=u.Vector4(1.,1.,1.,1.055),
        color_saturation=u.Vector4(1.,1.,1.,.925),
        color_gain_shadows=u.Vector4(.90,.97,1.08,1.),
        color_gain_highlights=u.Vector4(1.02,1.0,.95,1.),
    ).items():prop(k,v)
    # A direct runtime update preserves the first-person Blueprint camera and its attachments.
    camera.post_process_settings=settings
    camera.set_post_process_blend_weight(1.)
def configure(g):
    for cmd in ('r.SSR.Quality 4','r.SSR.Temporal 1','r.AmbientOcclusion.Method 0',
        'r.AmbientOcclusionLevels -1','r.AmbientOcclusionMaxQuality 100','r.BloomQuality 5',
        'r.DepthOfFieldQuality 2','r.ContactShadows 1'):
        u.SystemLibrary.execute_console_command(g.pc,cmd,g.pc)
    grade(g.camera)
    grade(g.cine.get_component_by_class(u.CameraComponent),True)
    u.log('DK_RENDER SSAO, SSR, bloom, DOF')
