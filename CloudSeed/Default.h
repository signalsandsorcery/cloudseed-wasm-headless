
#ifndef DEFAULT_INCLUDE
#define DEFAULT_INCLUDE

typedef unsigned char byte;
typedef unsigned int uint;
typedef unsigned long long ulong;

#ifdef _WIN32
#define __dllexport __declspec(dllexport)
#else
#define __dllexport __attribute__((visibility("default")))
#endif

#ifndef _MSC_VER
#ifndef __forceinline
#define __forceinline inline
#endif
#endif

#ifdef DEBUG
	#define __inline_always inline
#else
	#define __inline_always __forceinline
#endif

#endif

