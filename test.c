/*
This will be the test for C.
So I will first try to protect a variable. So first things first I will try to get any variable of python into C 
*/

#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <time.h>
#include <stdint.h>

static double now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);

    return (double)ts.tv_sec * 1e9 + (double)ts.tv_nsec;
}

static PyObject *bench(PyObject *self, PyObject *args) {
    Py_ssize_t iterations;
    int mode;

    if (!PyArg_ParseTuple(args, "ni", &iterations, &mode))
        return NULL;

    if (iterations <= 0 || mode < 0 || mode > 3) {
        PyErr_SetString(PyExc_ValueError, "Invalid iterations or mode");
        return NULL;
    }

    volatile Py_ssize_t sink = 0;

    double start = now_ns();

    for (Py_ssize_t i = 0; i < iterations; i++) {

        // Mode 0: Baseline
        if (mode == 0) {
            sink += (i & 1);
            continue;
        }

        PyThreadState *tstate = PyThreadState_Get();

        // Retrieve currently executing Python frame
        PyFrameObject *frame = PyThreadState_GetFrame(tstate);

        if (frame == NULL) {
            return NULL;
        }

        int line = 0;

        // Mode 1 and 3: Get line number
        if (mode == 1 || mode == 3) {
            line = PyFrame_GetLineNumber(frame);
            sink += line;
        }

        // Mode 2 and 3: Get filename
        if (mode == 2 || mode == 3) {
            PyCodeObject *code = PyFrame_GetCode(frame);

            if (code == NULL) {
                Py_DECREF(frame);
                return NULL;
            }

            PyObject *filename = PyObject_GetAttrString(
                (PyObject *)code,
                "co_filename"
            );

            Py_DECREF(code);
            if (filename == NULL) {
                Py_DECREF(frame);
                return NULL;
            }

            sink += (filename != NULL);

            Py_DECREF(filename);
        }

        Py_DECREF(frame);
    }

    double elapsed = now_ns() - start;

    // Keep sink observable.
    (void)sink;

    return PyFloat_FromDouble(elapsed / iterations);
}

static PyMethodDef methods[] = {
    {"bench", bench, METH_VARARGS, "Benchmark frame operations."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    "frame_bench",
    NULL,
    -1,
    methods
};

PyMODINIT_FUNC PyInit_frame_bench(void) {
    return PyModule_Create(&module);
}
