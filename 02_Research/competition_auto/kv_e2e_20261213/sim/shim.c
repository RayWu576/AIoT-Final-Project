
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <process.h>
int main(int argc, char **argv) {
    int link=1;
    const char *cc=getenv("TA_LOCAL_GCC");
    if(!cc) return 2;
    const char **args=calloc(argc+2,sizeof(char*));
    if(!args) return 3;
    args[0]=cc;
    for(int i=1;i<argc;++i) {
        if(!strcmp(argv[i],"-c")) link=0;
        args[i]=argv[i];
    }
    /* XSim on win64 emits IMAGE_REL_AMD64_ADDR32. Use a representable
       preferred image base. No change to the system or DLL settings. */
    if(link) args[argc]="-Wl,--image-base,0x400000";
    printf("TA_LOCAL_GCC %s (link=%d)\n",cc,link);fflush(stdout);
    return (int)_spawnv(_P_WAIT,cc,args);
}
