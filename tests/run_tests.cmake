# Ejecuta la suite de QtTest y deja su salida en la consola del ctest, para que
# el resultado sea el de la suite entera (cada caso y el total) y no un «1/1»
# sin detalle. Después puntúa los conjuntos de OCR por idioma: el test `core`
# solo pasa si cada idioma reconoce sus cuatro páginas al 100 %.
#
# El conjunto de retención (`ocr-corpus-lang-holdout`) se creó sin usarlo para
# ajustar el motor; aquí solo se exige el mínimo del proyecto, 60 %.
#
# Lo usa el test `core` de CMakeLists.txt.
if(NOT DEFINED TEST_EXE OR NOT DEFINED REPORT)
    message(FATAL_ERROR "Faltan TEST_EXE o REPORT")
endif()

execute_process(COMMAND "${TEST_EXE}" -o "${REPORT},txt" RESULT_VARIABLE result)

if(EXISTS "${REPORT}")
    file(READ "${REPORT}" content)
    message("${content}")
endif()

if(NOT result EQUAL 0)
    message(FATAL_ERROR "La suite terminó con código ${result}")
endif()

if(NOT DEFINED KOMA_EXE)
    return()
endif()

foreach(lang en es ru ja zh ko)
    # Conjunto de ajuste: 100 % obligatorio.
    set(folder "${LANG_CORPUS}/${lang}")
    if(NOT EXISTS "${folder}/casos.txt")
        message(FATAL_ERROR "Falta el corpus del idioma ${lang}: ${folder}")
    endif()
    execute_process(
        COMMAND "${KOMA_EXE}" --ocr-score "${folder}" --lang "${lang}"
        RESULT_VARIABLE score
        OUTPUT_VARIABLE output
        ERROR_VARIABLE errors)
    message("OCR ${lang}:\n${output}${errors}")
    if(NOT score EQUAL 0)
        message(FATAL_ERROR "El OCR no reconoció todo el conjunto ${lang}")
    endif()

    # Conjunto de retención: mínimo del 60 %.
    set(holdout "${LANG_HOLDOUT}/${lang}")
    execute_process(
        COMMAND "${KOMA_EXE}" --ocr-score "${holdout}" --lang "auto"
        RESULT_VARIABLE holdoutScore
        OUTPUT_VARIABLE holdoutOutput
        ERROR_VARIABLE holdoutErrors)
    message("OCR retención ${lang} (auto):\n${holdoutOutput}${holdoutErrors}")
    if(NOT holdoutOutput MATCHES "TOTAL: ([0-9]+)/([0-9]+)")
        message(FATAL_ERROR "No se pudo leer el total de retención de ${lang}")
    endif()
    set(found ${CMAKE_MATCH_1})
    set(total ${CMAKE_MATCH_2})
    math(EXPR minimum "${total} * 60 / 100")
    if(found LESS minimum)
        message(FATAL_ERROR "Retención ${lang}: ${found}/${total}, por debajo del 60 %")
    endif()
endforeach()
