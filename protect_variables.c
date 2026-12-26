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
static PyTypeObject WatcherType;

typedef struct{
    PyObject_HEAD
    PyObject *wrapped;
    PyObject *root;
    PyObject *callback;
} WatcherObject;

typedef struct {
    PyObject *lineno;
    PyObject *filename;
} Metadata;

static Metadata get_filename_lineno(void) {
    Metadata meta = {NULL, NULL};

    PyFrameObject *frame = PyEval_GetFrame();
    if (!frame) return meta;

    PyCodeObject *code = PyFrame_GetCode(frame);
    if (!code) return meta;

    int line = PyFrame_GetLineNumber(frame);
    meta.lineno = PyLong_FromLong(line);
    meta.filename = PyObject_GetAttrString((PyObject *)code, "co_filename");
    Py_DECREF(code);

    return meta;
}

static int notify_change(WatcherObject *self, const char *action){
    if (self->callback && self->callback != Py_None){

        Metadata meta = get_filename_lineno();
        if (!meta.lineno)   { meta.lineno = Py_None;   Py_INCREF(meta.lineno); }
        if (!meta.filename) { meta.filename = Py_None; Py_INCREF(meta.filename); }

        PyObject *action_obj = PyUnicode_FromString(action);
        if (!action_obj) {
            Py_DECREF(meta.lineno);
            Py_DECREF(meta.filename);
            return -1;
        }

        PyObject *result = PyObject_CallFunctionObjArgs(
            self->callback,
            action_obj,
            self->wrapped,
            self->root,
            meta.lineno,
            meta.filename,
            NULL
        );

        Py_DECREF(action_obj);
        Py_DECREF(meta.lineno);
        Py_DECREF(meta.filename);

        if (!result) return -1;
        Py_DECREF(result);
    }
    return 0;
}

static PyObject *wrap_object(PyObject *target, PyObject *callback, PyObject *root); // a declaration to make it variable for maybe_wrap_child 

static PyObject *maybe_wrap_child(WatcherObject *parent, PyObject *child){
    if (!child || child == Py_None){
        return NULL;
    };
    if (PyObject_TypeCheck(child, &WatcherType)){
        return child;};
    PyObject *wrapped_child = wrap_object(child, parent -> callback, parent->root);
    return wrapped_child;
}

#define UNWRAP(obj) (Py_IS_TYPE((obj), &WatcherType) ? ((WatcherObject *)(obj))->wrapped : (obj))

static void Watcher_dealloc(WatcherObject *self) {
    /*
    const char *notice = "deleting_varible";
    notify_change(self, notice); 
    */
    Py_XDECREF(self->wrapped); // This X decref thing just reduces the total no. of refrences but is NULL safe 
    Py_XDECREF(self->callback);
    Py_TYPE(self)->tp_free((PyObject *)self);
};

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
    if (!value) {
        if (notify_change(self, "delitem") < 0) return -1;
        return PyObject_DelItem(self->wrapped, key);
    }
    if (notify_change(self, "setitem") < 0) return -1;
    return PyObject_SetItem(self->wrapped, key, value);
}

static PyObject *Watcher_subscript(WatcherObject *self, PyObject *key){
    PyObject *item = PyObject_GetItem(self->wrapped, key);
    return maybe_wrap_child(self, item);
}

static Py_ssize_t Watcher_length(WatcherObject *self){
    return PyObject_Length(self->wrapped);
}

static PyObject *Watcher_richcompare(WatcherObject *self, PyObject *other, int op){
    return PyObject_RichCompare(self->wrapped, UNWRAP(other), op);
}

static Py_hash_t Watcher_hash(WatcherObject *self){
    return PyObject_Hash(self->wrapped);
}

static PyObject *Watcher_call(WatcherObject *self, PyObject *args, PyObject *kwargs){ // if the to be traced is actually callable, idk why would anyone choose to track a func or what he would expect but i have to keep it just in case of accident 
    if (notify_change(self, "call") < 0 ) return NULL;
    PyObject *res = PyObject_Call(self->wrapped, args, kwargs);
    return maybe_wrap_child(self, res);
}

// below code useful for defining multiple operations like add subtract etc. easily 
#define DEFINE_BINARY(NAME, CAPI_FUNC) \
    static PyObject *Watcher_##NAME(PyObject *a, PyObject *b){ \
        PyObject *left = UNWRAP(a);                             \
        PyObject *right = UNWRAP(b);                             \
        return CAPI_FUNC(left, right);                            \
    };
DEFINE_BINARY(add, PyNumber_Add);
DEFINE_BINARY(subtract, PyNumber_Subtract);
DEFINE_BINARY(multiply, PyNumber_Multiply);

//DEFINE_BINARY(divide, PyNumber_Divide); this is removed in python 2, just realized
DEFINE_BINARY(remainder, PyNumber_Remainder);
DEFINE_BINARY(lshift, PyNumber_Lshift);
DEFINE_BINARY(rshift, PyNumber_Rshift);
DEFINE_BINARY(and   , PyNumber_And); // idk what it is, chatgpt suggested to add it 
DEFINE_BINARY(xor, PyNumber_Xor);
DEFINE_BINARY(or, PyNumber_Or);
DEFINE_BINARY(floor_divide, PyNumber_FloorDivide);
DEFINE_BINARY(true_divide, PyNumber_TrueDivide);
DEFINE_BINARY(matrix_multiply, PyNumber_MatrixMultiply);

static PyObject *Watcher_power(PyObject *a, PyObject *b, PyObject *mod){
    return PyNumber_Power(UNWRAP(a), UNWRAP(b), UNWRAP(mod));
}

static PyObject *Watcher_negative(WatcherObject *a){
    return PyNumber_Negative(a->wrapped);
}
static PyObject *Watcher_positive(WatcherObject *a){
    return PyNumber_Positive(a->wrapped);
}
static PyObject *Watcher_absolute(WatcherObject *a){
    return PyNumber_Absolute(a->wrapped);
}
static PyObject *Watcher_invert(WatcherObject *a){
    return PyNumber_Invert(a->wrapped);
}

static int Watcher_bool(WatcherObject *self) {
    return PyObject_IsTrue(self->wrapped);
}

#define DEFINE_INPLACE_BINARY(NAME, CAPI_FUNC, ACTION_STR)                  \
    static PyObject *Watcher_##NAME(WatcherObject *self, PyObject *other) { \
        if (notify_change(self, ACTION_STR) < 0) return NULL;              \
        PyObject *res = CAPI_FUNC(self->wrapped, UNWRAP(other));           \
        if (!res) return NULL;                                             \
        Py_DECREF(self->wrapped);                                          \
        self->wrapped = res;                                               \
        Py_INCREF(self);                                                   \
        return (PyObject *)self;                                           \
    }

DEFINE_INPLACE_BINARY(inplace_add, PyNumber_InPlaceAdd, "inplace_add");
DEFINE_INPLACE_BINARY(inplace_subtract, PyNumber_InPlaceSubtract, "inplace_subtract");
DEFINE_INPLACE_BINARY(inplace_multiply, PyNumber_InPlaceMultiply, "inplace_multiply");
DEFINE_INPLACE_BINARY(inplace_remainder, PyNumber_InPlaceRemainder, "inplace_remainder");
DEFINE_INPLACE_BINARY(inplace_lshift, PyNumber_InPlaceLshift, "inplace_lshift");
DEFINE_INPLACE_BINARY(inplace_rshift, PyNumber_InPlaceRshift, "inplace_rshift");
DEFINE_INPLACE_BINARY(inplace_xor, PyNumber_InPlaceXor, "inplace_xor");
DEFINE_INPLACE_BINARY(inplace_and, PyNumber_InPlaceAnd, "inplace_and");
DEFINE_INPLACE_BINARY(inplace_or, PyNumber_InPlaceOr, "inplace_or");
DEFINE_INPLACE_BINARY(inplace_floor_div, PyNumber_InPlaceFloorDivide, "inplace_floor_divide");
DEFINE_INPLACE_BINARY(inplace_true_div, PyNumber_InPlaceTrueDivide, "inplace_true_divide");
DEFINE_INPLACE_BINARY(inplace_matrix_mult, PyNumber_InPlaceMatrixMultiply, "inplace_matrix_multiply");
DEFINE_INPLACE_BINARY(sq_inplace_concat, PySequence_InPlaceConcat, "inplace_concat");

static PyObject *Watcher_inplace_power(WatcherObject *self, PyObject *other, PyObject *mod){
    if (notify_change(self, "inplace_power")< 0) {return NULL;};
    PyObject *result = PyNumber_InPlacePower(self->wrapped, UNWRAP(other), UNWRAP(mod));
    if (!result) return NULL;
    Py_DECREF(self->wrapped);
    self->wrapped = result;
    Py_INCREF(self->wrapped);
    return (PyObject *)self;
};

static PyObject *Watcher_inplace_sq_repeat(WatcherObject *self, Py_ssize_t count){
    if (notify_change(self, "sq_inplace_repeat") < 0 ) return NULL;
    PyObject *res = PySequence_InPlaceRepeat(self->wrapped, count);
    if (!res){
        return NULL;
    };
    Py_DECREF(self->wrapped);
    self->wrapped = res;
    Py_INCREF(self->wrapped);
    return (PyObject *)self;
};
typedef struct {
    PyObject_HEAD
    PyObject *inner_iter; // the iterator on the obj
    WatcherObject *parent; // the actual objects 
} WatcherIterObject; // this is necessary bcz it defines the instance of the variable, like what the variable actually is not to be confused with the IterType


static void WatcherIter_dealloc(WatcherIterObject *obj){
    Py_XDECREF(obj -> inner_iter);
    Py_XDECREF(obj -> parent);
    Py_TYPE(obj)->tp_free((PyObject *)obj);
}

static PyObject *WatcherIter_next(WatcherIterObject *self){
    PyObject *item = PyIter_Next(self->inner_iter);
    if (!item){return NULL;};
    return maybe_wrap_child(self->parent, item);
}

static PyObject *WatcherIter_iter(PyObject *self){
    Py_INCREF(self);
    return self;
}

static PyTypeObject WatcherIterType = { // this is how the actual iter obj behaves, the chracterstics it has 
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "protect_variables.WatcherIter", // name of the type 
    .tp_basicsize = sizeof(WatcherIterObject), // The size to give to python so it can alloc that for this 
    .tp_flags = Py_TPFLAGS_DEFAULT,
    .tp_dealloc = (destructor)WatcherIter_dealloc, // what happens when the iterator is destoryed -> break happens 
    .tp_iter = WatcherIter_iter, // what happens when someone does itr(iterator) -> currently just returns self
    .tp_iternext = (iternextfunc)WatcherIter_next // what happens when someone does next(iterator)
};

static PyObject *wrap_iter(PyObject *inner_item, WatcherObject *parent){
    WatcherIterObject *it = PyObject_New(WatcherIterObject, &WatcherIterType); // defines the shape, memory by object and functionality by type
    if (!it){
        Py_DECREF(inner_item);
        return NULL;
    }
    Py_INCREF(parent);
    it->inner_iter = inner_item; // puts iterator into the object 
    it->parent = parent; //puts the actual content of the parent into the object 
    return (PyObject *)it; // returns as a python object 
}

static PyObject *Watcher_iter(WatcherObject *item){ // this gets the original item
    PyObject *nxt = PyObject_GetIter(item->wrapped); //made the iterator 
    if (!nxt){return NULL;};
    return wrap_iter(nxt, item); // give the iterator and actual content to the wraper
}

typedef struct {
    PyObject_HEAD
    WatcherObject *watcher;
    PyObject *method;
} MethodHookObject;

static void MethodHook_dealloc(MethodHookObject *self){
    Py_XDECREF(self->watcher);
    Py_XDECREF(self->method);
    Py_TYPE(self)-> tp_free((PyObject *)self);
};

static PyObject *MethodHook_call(MethodHookObject *self, PyObject *args, PyObject *kwargs){
    if (notify_change(self->watcher, "method_call")< 0 ){return NULL;};
    PyObject *res = PyObject_Call(self->method, args, kwargs);
    return maybe_wrap_child(self->watcher, res);
};

static PyTypeObject MethodHookType = { // define the actual type of the object
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "protected_variables.MethodHook",
    .tp_basicsize = sizeof(MethodHookObject),
    .tp_flags= Py_TPFLAGS_DEFAULT,
    .tp_dealloc  = (destructor)MethodHook_dealloc,
    .tp_call = (ternaryfunc)MethodHook_call
};

static PyObject *Watcher_getattro(WatcherObject *self, PyObject *name){
    PyObject *attr = PyObject_GetAttr(self->wrapped, name);
    if (!attr){return NULL;};

    if (PyCallable_Check(attr)){
        MethodHookObject *hook = PyObject_New(MethodHookObject, &MethodHookType);
        if (!hook){Py_DECREF(attr); return NULL;};
        Py_INCREF(self);
        hook->watcher = self;
        hook->method = attr;
        return (PyObject *)hook;
    };
    return maybe_wrap_child(self, attr);
}

static PyNumberMethods Watcher_as_number = {
    .nb_add = Watcher_add,
    .nb_subtract = Watcher_subtract,
    .nb_multiply = Watcher_multiply,
    .nb_remainder = Watcher_remainder,
    .nb_power = (ternaryfunc)Watcher_power,
    .nb_negative = (unaryfunc)Watcher_negative,
    .nb_positive = (unaryfunc)Watcher_positive,
    .nb_absolute = (unaryfunc)Watcher_absolute,
    .nb_bool = (inquiry)Watcher_bool,
    .nb_invert = (unaryfunc)Watcher_invert,
    .nb_lshift = Watcher_lshift,
    .nb_rshift = Watcher_rshift, 
    .nb_and = Watcher_and,
    .nb_or = Watcher_or,
    .nb_xor = Watcher_xor,
    .nb_floor_divide = Watcher_floor_divide,
    .nb_true_divide = Watcher_true_divide,
    .nb_matrix_multiply = Watcher_matrix_multiply,

    .nb_inplace_add = (binaryfunc)Watcher_inplace_add,
    .nb_inplace_subtract = (binaryfunc)Watcher_inplace_subtract,
    .nb_inplace_remainder = (binaryfunc)Watcher_inplace_remainder,
    .nb_inplace_power = (ternaryfunc)Watcher_inplace_power,
    .nb_inplace_lshift = (binaryfunc)Watcher_inplace_lshift,
    .nb_inplace_rshift = (binaryfunc)Watcher_inplace_rshift,
    .nb_inplace_xor = (binaryfunc)Watcher_inplace_xor,
    .nb_inplace_and = (binaryfunc)Watcher_inplace_and,
    .nb_inplace_or = (binaryfunc)Watcher_inplace_or,
    .nb_inplace_floor_divide = (binaryfunc)Watcher_inplace_floor_div,
    .nb_inplace_true_divide = (binaryfunc)Watcher_inplace_true_div,
    .nb_inplace_matrix_multiply = (binaryfunc)Watcher_inplace_matrix_mult,
    .nb_inplace_multiply = (binaryfunc)Watcher_inplace_multiply
};

static PySequenceMethods Watcher_as_sequence = {
    .sq_length = (lenfunc)Watcher_length,
    .sq_inplace_concat = (binaryfunc)Watcher_sq_inplace_concat,
    .sq_inplace_repeat = (ssizeargfunc)Watcher_inplace_sq_repeat
};

static PyMappingMethods Watcher_as_mapping = {
    .mp_length = (lenfunc)Watcher_length,
    .mp_subscript = (binaryfunc)Watcher_subscript,
    .mp_ass_subscript = (objobjargproc)Watcher_setitem
};

static PyTypeObject WatcherType = {
    PyVarObject_HEAD_INIT(NULL,0)
    .tp_name = "protect_variables.Watcher",
    .tp_basicsize = sizeof(WatcherObject),
    .tp_flags = Py_TPFLAGS_DEFAULT,
    .tp_dealloc = (destructor)Watcher_dealloc,
    .tp_repr = (reprfunc)Watcher_repr, 
    .tp_str = (reprfunc)Watcher_str,
    .tp_hash = (hashfunc)Watcher_hash, 
    .tp_call = (ternaryfunc)Watcher_call,
    .tp_getattro = (getattrofunc)Watcher_getattro,
    .tp_setattro = (setattrofunc)Watcher_setattro,
    .tp_richcompare = (richcmpfunc)Watcher_richcompare,
    .tp_iter = (getiterfunc)Watcher_iter, 
    .tp_as_number = &Watcher_as_number,
    .tp_as_sequence = &Watcher_as_sequence,
    .tp_as_mapping = &Watcher_as_mapping 
};

static PyObject *wrap_object(PyObject *target, PyObject *callback, PyObject *root) {
    WatcherObject *proxy = PyObject_New(WatcherObject, &WatcherType);
    if (!proxy) return NULL;

    Py_INCREF(target);
    Py_INCREF(callback);
    PyObject *actual_root = (root == NULL || root == Py_None) ? target : root;
    Py_INCREF(actual_root);
    proxy->wrapped = target;
    proxy->root = actual_root;
    proxy->callback = callback;

    return (PyObject *)proxy;
}

static PyObject *watch(PyObject *self, PyObject *args){
    PyObject *target;
    PyObject *callback = Py_None;
    PyObject *root = Py_None;
    if (!PyArg_ParseTuple(args, "O|OO", &target, &callback, &root)){
        return NULL;
    }
    return wrap_object(target, callback, root);
}
//######################################################################################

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
    if (PyType_Ready(&WatcherIterType) < 0) return NULL;

    PyObject *m = PyModule_Create(&protect_variables);
    if (!m) return NULL;

    Py_INCREF(&WatcherType);
    PyModule_AddObject(m, "Watcher", (PyObject *)&WatcherType);
    return m;
}