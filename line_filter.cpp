#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <unordered_map> // its a dict equivalent in c++
#include <span>
#include <initializer_list>

Py_Initialize();
PyObject* ast = PyImport_ImportModule("ast");

class LineFilter {
public:

    std::string code_str; // define the variables 
    using PyList = std::vector<PyObject*>;
    std::unordered_map<PyType, std::span<const std::string> > BUILTIN_MUTATORS = {
        {PyType::List, {"append", "extend", "insert", "remove", "pop", "clear", "sort", "reverse"}},
        {PyType::Dict, {"update", "pop", "popitem", "clear", "setdefault"}},
        {PyType::Set, {"and", "discard", "remove", "pop", "clear", "update", "intersection_update", 
                  "difference_update", "symmetric_difference_update"}},
        {PyType::Tuple, {}}
    };

    PyList SCOPE_NODES = {PyObject_GetAttrString(ast, "FunctionDef"), 
                          PyObject_GetAttrString(ast, "AsyncFunctionDef"),
                          PyObject_GetAttrString(ast, "GeneratorExp")};
    PyList out_changes;
    PyList out_not_changes;
    PyList known_types;
    PyList known_pure_functions;
    PyObject* Name_node = get_ast_attr("Name");
    PyObject* Load_node = get_ast_attr("Load");
    PyObject* Store_node = get_ast_attr("Store");
    PyObject* Del_node = get_ast_attr("Del");
    std::span<PyObject*> SAFE_NODES = {
    get_ast_attr("Expression"), get_ast_attr("Module"),
    get_ast_attr("Constant"),
    get_ast_attr("Tuple"), get_ast_attr("List"), get_ast_attr("Set"), get_ast_attr("Dict"),
    get_ast_attr("BinOp"), get_ast_attr("UnaryOp"), get_ast_attr("BoolOp"), get_ast_attr("Compare"),
    get_ast_attr("IfExp"),
    get_ast_attr("Add"), get_ast_attr("Sub"), get_ast_attr("Div"), get_ast_attr("FloorDiv"), get_ast_attr("Mod"), get_ast_attr("Pow"),
    get_ast_attr("LShift"), get_ast_attr("RShift"), get_ast_attr("BitOr"), get_ast_attr("BitXor"), get_ast_attr("BitAnd"), get_ast_attr("MatMult"),
    get_ast_attr("UAdd"), get_ast_attr("USub"), get_ast_attr("Not"), get_ast_attr("Invert"),
    get_ast_attr("And"), get_ast_attr("Or"),
    get_ast_attr("Eq"), get_ast_attr("NotEq"), get_ast_attr("Lt"), get_ast_attr("LtE"), get_ast_attr("GtE"),
    get_ast_attr("In"), get_ast_attr("NotIn"),
    get_ast_attr("Load"),
    get_ast_attr("Slice"),
    get_ast_attr("JoinedStr"),get_ast_attr("FormattedValue")
};
    static int hasattr(PyObject* obj, std::string attribute){
        int result = PyObject_HasAttr(obj, attribute);
        if (result<0){
            PyErr_SetString(PyExc_RuntimeError, "Isinstance Evaluation Failed");
        };
        return result;
    };

    static int isinstance(PyObject* obj, PyObject* cls){
        int result = Py_TYPE(obj) == (cls); // get check the type
        if (result <0){ // if result is -1
            PyErr_SetString(PyExc_RuntimeError, "Isinstance Evaluation Failed");
        }
        return result;
    };
    static int isinstance(PyObject* obj, std::initializer_list<PyObject*> classes){
        
        for (PyObject* cls : classes){

        }
        return result; 
    };

    static std::string pyobj_to_string(PyObject* obj) {
        if (obj == nullptr || obj == Py_None) {
            return "";
        }
        Py_ssize_t size = 0; // dynamic size 
        const char* buf = PyUnicode_AsUTF8AndSize(obj, &size); // convert to a buffer
        if (buf == nullptr) {
            return "";
        }
        return std::string(buf, size); // return as a string 
    };

    static PyObject* get_ast_attr(std::string attribute){
        return PyObject_GetAttrString(ast, attribute);
    };
    static PyObject* get_code_str(PyObject* path_obj = nullptr, PyObject* code_obj = nullptr) { // this func takes the path and code obj and provides code_str
        if (code_obj == nullptr || code_obj == Py_None) { // check if code object is present
            if (path_obj == nullptr || path_obj == Py_None) { // checks if path obj is also None
                PyErr_SetString(PyExc_ValueError, "Either path or code_str should be provided"); // Raise Value Error
                return nullptr;
            }

            std::string file_path = pyobj_to_string(path_obj);// cnovert into a string
            std::ifstream code_file(file_path);

            if (!code_file.is_open()) {
                PyErr_SetString(PyExc_FileNotFoundError, "Could not open path.");
                return nullptr;
            }

            std::ostringstream ss;
            ss << code_file.rdbuf();
            std::string content = ss.str();
            return PyUnicode_FromStringAndSize(content.data(), content.size());
        }; 
        
        else {
            Py_INCREF(code_obj);
            return code_obj;
        };
    };

    static PyObject* parse_code(PyObject* code_obj){
        PyObject* tree = PyObject_CallMethod(ast, "parse", "s", code);
        return tree;
    };

    
    static bool pure_expression(PyObject *node){ // rebuild with while Loop instead of recursion
        PyTypeObject* node_types = Py_TYPE(node);
        if (isinstance(node, Name_node)){ // replace isinstance based approach with pointer comparision based one
            return isinstance(node->ctx, Load_node);
        };
        else if(hasattr(node, "ctx") && isinstance(node->ctx, {Store_node, Del_node})){
            return 0;
        }
        else if isinstance(){}

        //else if()
    }

    LineFilter(PyObject* file_path_obj = nullptr, PyObject* code_str_obj = nullptr, std::vector<PyObject*> known_pure_functions)
        : 
          code_str(get_code_str(file_path_obj, code_str_obj)),
          known_pure_functions(std::move(known_pure_functions)) {};  
    
};  
