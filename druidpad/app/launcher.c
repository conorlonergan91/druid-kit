/* DruidPad.app's main program (built by install.sh).

   macOS gives Accessibility (keys) and Screen Recording (pictures) to the app whose main program started a
   process, so this launcher starts Resources/run.sh and waits for it. The permissions then belong to DruidPad.app
   alone: not to Terminal, and not to python3 in general. It never execs (that would hand the process to another
   program); it stays the parent and passes Stop/quit signals on. */
#include <errno.h>
#include <libgen.h>
#include <limits.h>
#include <signal.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif

extern char **environ;
static pid_t child = 0;

static void pass_on(int sig) {
  if (child > 0) kill(child, sig);
}

static int own_path(char *out, size_t size) {
#ifdef __APPLE__
  char exe[PATH_MAX];
  uint32_t n = sizeof exe;
  if (_NSGetExecutablePath(exe, &n) != 0) return -1;
  return realpath(exe, out) ? 0 : -1;
#else /* Linux, for the tests */
  ssize_t n = readlink("/proc/self/exe", out, size - 1);
  if (n < 0) return -1;
  out[n] = 0;
  return 0;
#endif
}

int main(void) {
  char self[PATH_MAX], script[PATH_MAX];
  if (own_path(self, sizeof self) != 0) return 70;
  /* .../DruidPad.app/Contents/MacOS/DruidPad -> .../DruidPad.app/Contents/Resources/run.sh */
  if (snprintf(script, sizeof script, "%s/../Resources/run.sh", dirname(self)) >= (int)sizeof script) return 70;
  char *args[] = {"/bin/bash", script, NULL};
  signal(SIGTERM, pass_on);
  signal(SIGINT, pass_on);
  signal(SIGHUP, pass_on);
  if (posix_spawn(&child, "/bin/bash", NULL, NULL, args, environ) != 0) return 71;
  int status = 0;
  while (waitpid(child, &status, 0) < 0) {
    if (errno != EINTR) return 72;
  }
  return WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
