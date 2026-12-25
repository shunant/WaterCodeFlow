/*
Protecting approach wont work... i would now make it so that the func returns a new but tampered variable 
that func would possess all the capabilites of a variable but whenever a change takes place it would just do a little beep 
a simple alert would be enough for this task. 
Currently searching how to do it.

Basic approach would be to return create a func that returns the obj back. 

Currently not a way to do it. Still thinking 
Still no way.... 
still searching 
So i belive that there is a 
Huh

*/

// self is the name of the object i am using throught the code.... when confused about self remember it is just the name of the obj i am dealing with 

#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>

 typedef struct{
    PyObject_HEAD
    Py_Object *wrapped;
    PyObject *callback;
} WatcherObject;


static int notify_change(WatcherObject *self, const char *action){
    if (self->callback && self->callback != Py_None){
        PyObject *result = PyObject_CallFunction(self->callback, "s",action);
        if (!result){return -1;}   
        Py_DECREF(result);} // this decreases the refrence count.... basically saying that there are currently now n-1 user for this obj
    return 0;
}


static PyObject maybe_wrap_child(WatcherObject *parent, PyObject *child){
    if (!child || child == Py_None){
        return NULL;
    };
    if (PyObject_TypeCheck(child, &WatcherType)){
        return child;};
    PyObject *wrapped_child = wrap_object(child, parent -> callback);
    return wrapped_child;
}

#define unwrap(obj) (
    Py_IS_TYPE(obj, &WatcherType) ? ((WatcherObject *)obj) -> wrapper : (obj) // condition? if true: if false, unwraps the obj
)


static void Watcher_dealloc(WatcherObject *self) {
    Py_XDECREF(self->wrapped); // This X decref thing just reduces the total no. of refrences but is NULL safe 
    Py_XDECREF(self->callback);
    Py_TYPE(self)->tp_free((PyObject *)self);
}

static PyObject *Watcher_repr(WatcherObject *self){
    return PyObject_Repr(self->wrapped); // represent the wrapped object as the regular python print wold 
}

static PyObject *Watcher_str(WatcherObject *obj){
    return PyObject_Str(obj->wrapped);
}

static int Watcher_setattro(WatcherObject *self, PyObject *key, PyObject *value){
    if (notify_change(self, "setattr") < 0){return -1;}; 
    return PyObject_SetAttr(self->wrapped, key, value); 
}

static int Watcher_setitem(WatcherObject *self, PyObject *key, PyObject *value){
    if (notify_change(self, "setitem") < 0){return -1;};
    if (!value || value == Py_None){
        PyObject_DelItem(self->wrapped, key);
    };
    return PyObject_SetAttr(self->wrapped, key, value);
}

static PyObject *Watcher_subscript(WatcherObject *self, PyObject *key){
    PyObject *item = PyObject_GetItem(self->wrapped, key);
    return maybe_wrap_child(self, item);
}

//###########################################################################################

static PyMethodDef Methods[] = {
    {"watch", watch, METH_VARARGS, "Wrap an object to trigger a callback on mutation."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef protect_variables = {
    PyModuleDef_HEAD_INIT,
    "protect_variables",
    NULL,
    -1,
    Methods
};

PyMODINIT_FUNC PyInit_protect_variables(void) {
    if (PyType_Ready(&WatcherType) < 0) return NULL;
    if (PyType_Ready(&MethodHookType) < 0) return NULL;

    PyObject *m = PyModule_Create(&protect_variables);
    if (!m) return NULL;

    Py_INCREF(&WatcherType);
    PyModule_AddObject(m, "Watcher", (PyObject *)&WatcherType);
    return m;
}