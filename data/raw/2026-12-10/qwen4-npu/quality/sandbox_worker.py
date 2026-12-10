"""Internal worker. Invoke only in the grader's Linux namespaces."""
import ast
import contextlib
import ctypes
import errno
import json
import os
import resource
import socket
import sys
import types


def restrict():
    for kind, limit in (
        (resource.RLIMIT_AS, 128 * 1024**2),
        (resource.RLIMIT_CPU, 1),
        (resource.RLIMIT_FSIZE, 32 * 1024),
        (resource.RLIMIT_CORE, 0),
        (resource.RLIMIT_NOFILE, 32),
        (resource.RLIMIT_NPROC, 0),
    ):
        resource.setrlimit(kind, (limit, limit))

    # Process, namespace, networking and executable-launch syscalls are absent.
    lib = ctypes.CDLL('libseccomp.so.2')
    ptr, integer, word = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32
    lib.seccomp_init.argtypes = [word]
    lib.seccomp_init.restype = ptr
    lib.seccomp_rule_add.argtypes = [ptr, word, integer, ctypes.c_uint]
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_load.argtypes = [ptr]
    lib.seccomp_release.argtypes = [ptr]
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)  # SCMP_ACT_ERRNO
    if not ctx:
        raise RuntimeError('seccomp initialization')
    allowed = """
        read write readv writev close fstat newfstatat statx lseek pread64 openat
        getdents64 readlink readlinkat getcwd access faccessat faccessat2 statfs
        fcntl ioctl mmap mprotect munmap mremap madvise brk futex
        getrandom getpid gettid getuid geteuid getgid getegid clock_gettime
        gettimeofday time clock_nanosleep nanosleep getrusage sysinfo
        rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack exit exit_group
    """
    for name in allowed.split():
        number = lib.seccomp_syscall_resolve_name(name.encode())
        if number < 0 or lib.seccomp_rule_add(ctx, 0x7fff0000, number, 0) != 0:
            raise RuntimeError('seccomp rule ' + name)
    if lib.seccomp_load(ctx) != 0:
        raise RuntimeError('seccomp load')
    lib.seccomp_release(ctx)


class Discard:
    def write(self, text):
        return len(text)

    def flush(self):
        pass


def json_value(value):
    # Python tuples, iterators and bool-as-int are not specified list/int returns.
    if value is None or type(value) in (str, bool, int):
        return value
    if type(value) is list:
        return [json_value(v) for v in value]
    if type(value) is dict and all(type(k) is str for k in value):
        return {k: json_value(v) for k, v in value.items()}
    raise TypeError('unexpected return type')


def check_sandbox():
    if any(os.path.exists(p) for p in ('/home', '/proc', '/sys', '/dev/accel', '/hidden', '/etc', '/run')):
        raise RuntimeError('unexpected sandbox mount')
    if not os.statvfs('/').f_flag & os.ST_RDONLY:
        raise RuntimeError('writable root')
    try:
        sock = socket.socket()
    except PermissionError:
        pass
    else:
        sock.close()
        raise RuntimeError('socket creation permitted')


def main():
    request = json.load(sys.stdin)
    # Check before installing seccomp: --disable-userns and no_new_privs are
    # established by the launcher; the worker's own raw invocation is unsupported.
    if not os.statvfs('/').f_flag & os.ST_RDONLY or os.path.exists('/home'):
        raise RuntimeError('sandbox required')
    restrict()
    check_sandbox()
    print('READY', flush=True)
    if request.get('probe'):
        print('{"probe":true}')
        return
    try:
        module = types.ModuleType('submission')
        sys.modules['submission'] = module
        with contextlib.redirect_stdout(Discard()), contextlib.redirect_stderr(Discard()):
            source = request['source']
            if 'shape' in request:
                tree = ast.parse(source, filename='submission.py')
                shape = [[type(n).__name__, getattr(n, 'name', None)] for n in tree.body]
                if shape != request['shape']:
                    raise ValueError('extra top-level statements')
            exec(compile(source, 'submission.py', 'exec'), module.__dict__)
            args = request['args']
            returned = module.__dict__[request['call']](*args)
            answer = {'value': json_value(returned)}
            if request.get('return_args'):
                answer['args'] = json_value(args)
        result = json.dumps(answer, allow_nan=False)
    except BaseException as exc:
        result = json.dumps({'error': type(exc).__name__})
    print(result, flush=True)


if __name__ == '__main__':
    main()

