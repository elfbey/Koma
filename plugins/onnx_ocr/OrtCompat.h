#pragma once

// onnxruntime_c_api.h usa anotaciones SAL que solo aporta el compilador de
// Microsoft. Con GCC/MinGW no existen y rompen el análisis sintáctico, así que
// se neutralizan a vacío antes de incluir la cabecera. No afectan al
// comportamiento: son solo documentación para el analizador estático.

#if defined(__GNUC__) && !defined(_MSC_VER)

#define _Success_(expr)
#define _In_reads_(size)
#define _In_reads_opt_(size)
#define _Out_writes_(size)
#define _Out_writes_opt_(size)
#define _Out_writes_all_(size)
#define _Out_writes_bytes_(size)
#define _Inout_updates_(size)
#define _When_(condition, annotation)
#define _Check_return_
#define _In_
#define _In_opt_
#define _In_z_
#define _Inout_
#define _Inout_opt_
#define _Out_
#define _Out_opt_
#define _Outptr_
#define _Outptr_opt_
#define _Ret_maybenull_
#define _Ret_notnull_
#define _Frees_ptr_
#define _Frees_ptr_opt_
#define _Post_invalid_

#endif // __GNUC__ && !_MSC_VER

#include <onnxruntime_c_api.h>
