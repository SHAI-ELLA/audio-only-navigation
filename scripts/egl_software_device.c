/* Opt-in adapter for pinned Habitat's hard-coded EGL device zero.
 * Expose only a device advertising EGL_MESA_device_software; never guess an
 * index or fall back to hardware. Loaded only by run_software.sh.
 */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static __eglMustCastToProperFunctionPointerType real_proc(const char *name) {
    PFNEGLGETPROCADDRESSPROC get_proc =
        (PFNEGLGETPROCADDRESSPROC)dlsym(RTLD_NEXT, "eglGetProcAddress");
    if (!get_proc) {
        fputs("audio-nav: cannot resolve EGL entry point\n", stderr);
        exit(EXIT_FAILURE);
    }
    return get_proc(name);
}

static EGLBoolean software_devices(EGLint capacity, EGLDeviceEXT *devices,
                                   EGLint *count) {
    PFNEGLQUERYDEVICESEXTPROC query =
        (PFNEGLQUERYDEVICESEXTPROC)real_proc("eglQueryDevicesEXT");
    PFNEGLQUERYDEVICESTRINGEXTPROC string =
        (PFNEGLQUERYDEVICESTRINGEXTPROC)real_proc("eglQueryDeviceStringEXT");
    EGLint total = 0;
    if (!count || (devices && capacity <= 0) || !query || !string)
        return EGL_FALSE;
    *count = 0;
    if (!query(0, NULL, &total) || total <= 0)
        return EGL_FALSE;
    EGLDeviceEXT *all = calloc((size_t)total, sizeof(*all));
    if (!all)
        return EGL_FALSE;
    EGLBoolean ok = query(total, all, &total);
    if (ok) {
        for (EGLint i = 0; i < total; ++i) {
            const char *extensions = string(all[i], EGL_EXTENSIONS);
            const char *match = extensions ?
                strstr(extensions, "EGL_MESA_device_software") : NULL;
            const size_t length = strlen("EGL_MESA_device_software");
            if (match && (match == extensions || match[-1] == ' ') &&
                (match[length] == '\0' || match[length] == ' ')) {
                if (devices)
                    devices[0] = all[i];
                *count = 1;
                break;
            }
        }
    }
    free(all);
    if (!*count)
        fputs("audio-nav: no Mesa software EGL device found\n", stderr);
    return ok;
}

EGLAPI __eglMustCastToProperFunctionPointerType EGLAPIENTRY
eglGetProcAddress(const char *name) {
    if (strcmp(name, "eglQueryDevicesEXT") == 0)
        return (__eglMustCastToProperFunctionPointerType)software_devices;
    return real_proc(name);
}
