#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <unordered_map> // its a dict equivalent in c++
#include <unordered_set>
#include <initializer_list>
#include <algorithm>
#include <pybind11/pybind11.h>
namespace py = pybind11;

PyObject* ast = nullptr;

class LineFilter {
public:
    
    void _find_pure_funcs(PyObject* node, std::unordered_set<PyObject*>& func_defs){// some order issue occured. so thats why defining it above
        PyList to_visit = {node};
        while(!to_visit.empty()){
            node = to_visit.back(); // gets the last item 
            to_visit.pop_back();// remove the last item
            if(isinstance(node, {ast_types["AsyncFunctionDef"], ast_types["FunctionDef"]})){
                if(pure_expression(node)){ // change this to just checking if the func is safe 
                    func_defs.insert(node);
                }
            }
            extend_vector_iter_child_nodes(to_visit, node);
        }
    };
    enum class PyType { List, Dict, Set, Tuple };
    std::unordered_map<std::string, PyObject*> init_ast_types() {
        std::unordered_map<std::string, PyObject*> m;
        for (const char* name : {"Name", "Load", "Store", "Del", "Delete",
                        "Call", "Assert", "Subscript", "Attribute",
                        "Starred", "Module", "Pass", "Import", "ImportFrom",
                        "FunctionDef", "AsyncFunctionDef", "Assign", "If", "While", "For"}) {
            m[name] = get_ast_attr(name);
        }
        return m;
    };

      

    using PyList = std::vector<PyObject*>;
    // this below func is ai gen
    static std::unordered_set<PyObject*> to_unordered_set(PyObject* py_list) {
        std::unordered_set<PyObject*> obj_set;
        if (py_list == nullptr || py_list == Py_None) {
            return obj_set;
        }
        Py_ssize_t size = PyList_Size(py_list);
        obj_set.reserve(size);
        for (Py_ssize_t i = 0; i < size; i++) {
            obj_set.insert(PyList_GetItem(py_list, i));
        }
        return obj_set;
    }
    std::unordered_map<std::string, PyObject*> ast_types = init_ast_types();
    PyObject* iter_child_nodes_func = get_ast_attr("iter_child_nodes"); 
    PyObject* source_node; // define the variables 
    std::vector<PyObject*> SAFE_NODES = init_safe_nodes();
    std::unordered_map<PyObject*, bool> resolutions;
    std::unordered_set<PyObject*> known_pure_functions;

    std::unordered_map<PyType, std::vector<std::string> > BUILTIN_MUTATORS = {
        {PyType::List, {"append", "extend", "insert", "remove", "pop", "clear", "sort", "reverse"}},
        {PyType::Dict, {"update", "pop", "popitem", "clear", "setdefault"}},
        {PyType::Set, {"and", "discard", "remove", "pop", "clear", "update", "intersection_update", 
                  "difference_update", "symmetric_difference_update"}},
        {PyType::Tuple, {}}
    };

    PyList SCOPE_NODES = {get_ast_attr("FunctionDef"), 
                          get_ast_attr("AsyncFunctionDef"),
                          get_ast_attr("GeneratorExp")};
    
    PyList out_changes;
    PyList out_not_changes;
    PyList known_types;
     

    #define SAFE_NODE_LIST \
        X(Expression) X(Module) X(Constant) \
        X(Tuple) X(List) X(Set) X(Dict) \
        X(BinOp) X(UnaryOp) X(BoolOp) X(Compare) X(IfExp) \
        X(Add) X(Sub) X(Div) X(FloorDiv) X(Mod) X(Pow) \
        X(LShift) X(RShift) X(BitOr) X(BitXor) X(BitAnd) X(MatMult) \
        X(UAdd) X(USub) X(Not) X(Invert) \
        X(And) X(Or) \
        X(Eq) X(NotEq) X(Lt) X(LtE) X(GtE) \
        X(In) X(NotIn) \
        X(Load) X(Slice) \
        X(JoinedStr) X(FormattedValue)

    static std::vector<PyObject*> init_safe_nodes() {
        std::vector<PyObject*> v;
        #define X(name) v.push_back(get_ast_attr(#name));
        SAFE_NODE_LIST
        #undef X
        return v;
    }
    
    static int hasattr(PyObject* obj, std::string attribute){
        int result = PyObject_HasAttrString(obj, attribute.c_str());
        if (result<0){ // if eroor occurs 
            PyErr_SetString(PyExc_RuntimeError, "Isinstance Evaluation Failed");
        }
        return result;
    };

    static int isinstance(PyObject* obj, PyObject* cls){
        int result = PyObject_IsInstance(obj, cls);
        if (result < 0) {
            PyErr_Print();
            return 0;
        }
        return result;
    };

    static int isinstance(PyObject* obj, const std::vector<PyObject*>& classes){
        for (PyObject* cls : classes){
            int result = PyObject_IsInstance(obj, cls);
            if (result < 0) {
                PyErr_Print();
                return 0;
            }
            if (result) return 1;
        }
        return 0;
    }

    static int isinstance(PyObject* obj, std::initializer_list<PyObject*> classes){
        for (PyObject* cls : classes){
            int result = PyObject_IsInstance(obj, cls);
            if (result < 0) {
                PyErr_Print();
                return 0;
            }
            if (result) return 1;
        }
        return 0;
    };
    static std::string pyobj_to_string(PyObject* &obj) {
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
        return PyObject_GetAttrString(ast, attribute.c_str());
    };
    PyObject* stmt = get_ast_attr("stmt");

    void extend_vector(std::vector<PyObject*>& vector, PyObject* py_list){
        Py_ssize_t len = PyList_Size(py_list);
        for(Py_ssize_t i = 0; i<len; i++){
            vector.push_back(PyList_GET_ITEM(py_list, i));
        };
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
        }
        else {
            Py_INCREF(code_obj);
            return code_obj;
        };
    };

    static PyObject* parse_code(PyObject* code_obj){
        PyObject* tree = PyObject_CallMethod(ast, "parse", "O", code_obj);
        return tree;
    };

    void extend_vector_iter_child_nodes(std::vector<PyObject*>& vector, PyObject* node){
        PyObject* iterator = PyObject_CallFunctionObjArgs(iter_child_nodes_func, node, NULL);
        if (iterator == nullptr) {
            PyErr_Print();  
            return;
        }
        PyObject* item;
        while((item = PyIter_Next(iterator)) !=nullptr){
            vector.push_back(item);
        }
        Py_DECREF(iterator);
        if (PyErr_Occurred()) {
            PyErr_Print();  // PyIter_Next returned NULL because of an error, not just "done"
        }
    };

    struct BuildCallFrame {
        PyObject* node;
        bool owned;               // true if we hold a new reference (came from iter_child_nodes)
        bool entered = false;     // have we done the pre-processing step for this node yet?
        bool pushed_scope = false;
        std::vector<PyObject*> children;
        size_t child_index = 0;
    };

    std::unordered_map<PyObject*, bool> build_call_resolutions(PyObject* root, std::unordered_set<PyObject*>& known_pure_functions) {
        std::vector<std::unordered_map<std::string, PyObject*>> scopes;
        scopes.emplace_back();  // scopes = [{}]

        std::unordered_map<PyObject*, bool> resolutions;  // call-node -> "resolves to a known-pure function?"

        std::vector<BuildCallFrame> stack;
        stack.push_back(BuildCallFrame{root, /*owned=*/false});

        while (!stack.empty()) {
            BuildCallFrame& frame = stack.back();
            PyObject* node = frame.node;

            if (!frame.entered) {
                frame.entered = true;

                if (isinstance(node, {ast_types["FunctionDef"], ast_types["AsyncFunctionDef"]})) {
                    PyObject* name_obj = PyObject_GetAttrString(node, "name");
                    std::string func_name = pyobj_to_string(name_obj);
                    Py_XDECREF(name_obj);

                    scopes.back()[func_name] = node;
                    scopes.emplace_back();
                    frame.pushed_scope = true;
                }

                if (isinstance(node, ast_types["Assign"])) {
                    PyObject* value = PyObject_GetAttrString(node, "value");

                    if (value != nullptr && isinstance(value, ast_types["Name"])) {
                        PyObject* id_obj = PyObject_GetAttrString(value, "id");
                        std::string source_name = pyobj_to_string(id_obj);
                        Py_XDECREF(id_obj);

                        PyObject* resolved_source = nullptr;
                        for (auto it = scopes.rbegin(); it != scopes.rend(); ++it) {
                            auto found = it->find(source_name);
                            if (found != it->end()) {
                                resolved_source = found->second;
                                break;
                            }
                        }

                        if (resolved_source != nullptr) {
                            PyObject* targets = PyObject_GetAttrString(node, "targets");
                            std::vector<PyObject*> target_vec;
                            extend_vector(target_vec, targets);
                            Py_XDECREF(targets);

                            for (PyObject* target : target_vec) {
                                if (isinstance(target, ast_types["Name"])) {
                                    PyObject* target_id_obj = PyObject_GetAttrString(target, "id");
                                    std::string target_id = pyobj_to_string(target_id_obj);
                                    Py_XDECREF(target_id_obj);
                                    scopes.back()[target_id] = resolved_source;
                                }
                            }
                        }
                    }
                    Py_XDECREF(value);
                }

                if (isinstance(node, ast_types["Call"])) {
                    PyObject* callee = PyObject_GetAttrString(node, "func");
                    std::string name;
                    bool have_name = false;

                    if (callee != nullptr) {
                        if (isinstance(callee, ast_types["Name"])) {
                            PyObject* id_obj = PyObject_GetAttrString(callee, "id");
                            name = pyobj_to_string(id_obj);
                            Py_XDECREF(id_obj);
                            have_name = true;
                        } 
                        else if (isinstance(callee, ast_types["Attribute"])) {
                            PyObject* attr_obj = PyObject_GetAttrString(callee, "attr");
                            name = pyobj_to_string(attr_obj);
                            Py_XDECREF(attr_obj);
                            have_name = true;
                        }
                    }
                    Py_XDECREF(callee);

                    PyObject* resolved = nullptr;
                    if (have_name) {
                        for (auto it = scopes.rbegin(); it != scopes.rend(); ++it) {
                            auto found = it->find(name);
                            if (found != it->end()) {
                                resolved = found->second;
                                break;
                            }
                        }
                    }

                    // fold the "is it in known_pure_functions" check in right here
                    bool is_pure = false;
                    if (resolved != nullptr) {
                        is_pure = known_pure_functions.contains(resolved);
                    }

                    resolutions[node] = is_pure;
                }

                extend_vector_iter_child_nodes(frame.children, node);
            }

            if (frame.child_index < frame.children.size()) {
                PyObject* child = frame.children[frame.child_index];
                frame.child_index++;
                stack.push_back(BuildCallFrame{child, /*owned=*/true});
            } 
            else {
                if (frame.pushed_scope) {
                    scopes.pop_back();
                }
                if (frame.owned) {
                    Py_DECREF(frame.node);
                }
                stack.pop_back();
            }
        }

        return resolutions;
    }

    
    int pure_expression(PyObject *node){ // rebuild with while Loop instead of recursion
        
        std::vector<PyObject*> current_chain = {node};
        std::vector<PyObject*> next_chain = {};

        while (!current_chain.empty()){
            for (PyObject* node : current_chain){
                
                if (isinstance(node, ast_types["Name"])){ // replace isinstance based approach with pointer comparision based one
                    if (isinstance(PyObject_GetAttrString(node, "ctx"), ast_types["Load"])){
                        continue;
                    }
                    else{
                        return 0;
                    }
                }
                else if(hasattr(node, "ctx") && isinstance(PyObject_GetAttrString(node, "ctx"), {ast_types["Store"], ast_types["Del"]})){
                    return 0;
                }

                else if (isinstance(node, ast_types["Delete"])){
                    return 0;
                }

                else if (isinstance(node, {ast_types["Pass"], ast_types["Import"], ast_types["ImportFrom"]})){
                    continue;
                }

                else if(isinstance(node, ast_types["Module"])){
                    extend_vector(next_chain, PyObject_GetAttrString(node, "body"));
                    continue;                    
                }

                else if(isinstance(node, SAFE_NODES)){
                    extend_vector_iter_child_nodes(next_chain, node);
                    continue;
                }
                else if (isinstance(node, ast_types["Assert"])) {
                    PyObject* test = PyObject_GetAttrString(node, "test");
                    PyObject* msg = PyObject_GetAttrString(node, "msg");
                    next_chain.push_back(test);
                    if (msg != Py_None) {
                        next_chain.push_back(msg);
                    }
                    continue;
                }
                else if(isinstance(node, {ast_types["Subscript"], ast_types["Attribute"]})) {
                    if (!(isinstance(PyObject_GetAttrString(node, "ctx"), ast_types["Load"]))) {
                        return 0;
                    };
                    extend_vector_iter_child_nodes(next_chain, node);
                    continue;
                }
                else if (isinstance(node, ast_types["Call"])) {
                    auto it = resolutions.find(node);
                    bool is_pure = (it != resolutions.end()) && it->second;

                    if (!is_pure) {
                        return false;
                    };
                    extend_vector_iter_child_nodes(next_chain, node);
                    continue;
                }
                else if(isinstance(node, ast_types["Starred"]) && isinstance(PyObject_GetAttrString(node, "ctx"), ast_types["Load"])) {
                    extend_vector_iter_child_nodes(next_chain, node);
                    continue;
                }
                else{
                    extend_vector_iter_child_nodes(next_chain, node);
                    continue;
                }
                return 0;
            }
            current_chain = next_chain;
            next_chain.clear();
        }
        return 1;
    };

    
    void handle_if_for_while_body(PyObject* node){
        for (PyObject* branch : {PyObject_GetAttrString(node, "orelse"), PyObject_GetAttrString(node, "body")}) {
            std::vector<PyObject*> stmts;
            extend_vector(stmts, branch);
            for (PyObject* n : stmts) {
                if (pure_expression(n)) {
                    out_not_changes.push_back(n);   
                }
            }
        }
    }
    void handle_if_while_test(PyObject* node_test, PyObject* node_type){

        PyObject* kwargs = PyDict_New(); // new dict of kwargs
        
        PyObject* empty_body = PyList_New(0);
        PyObject* empty_orelse = PyList_New(0);

        PyDict_SetItemString(kwargs, "test", node_test);
        PyDict_SetItemString(kwargs, "body", empty_body);
        PyDict_SetItemString(kwargs, "orelse", empty_orelse);

        Py_DECREF(empty_body);
        Py_DECREF(empty_orelse);                    
        PyObject* empty_args = PyTuple_New(0);
        PyObject* types_node = PyObject_Call(node_type, empty_args, kwargs);
        Py_DECREF(empty_args);
        Py_DECREF(kwargs);
        out_not_changes.push_back(types_node);        
    }
    PyObject* vector_to_pylist(const std::vector<PyObject*>& vec, bool steal_refs = false) {
        Py_ssize_t size = static_cast<Py_ssize_t>(vec.size());
        PyObject* py_list = PyList_New(size);
        if (!py_list) {
            return nullptr; // MemoryError is already set by Python
        }

        for (Py_ssize_t i = 0; i < size; ++i) {
            PyObject* item = vec[i];
            if (!item) {
                Py_DECREF(py_list);
                PyErr_SetString(PyExc_SystemError, "Null PyObject* encountered in vector");
                return nullptr;
            }

            // PyList_SetItem steals a reference. If the vector does NOT own the
            // references (borrowed), increment the refcount before passing it in.
            if (!steal_refs) {
                Py_INCREF(item);
            }

            // PyList_SET_ITEM is a faster macro safe to use on a newly created list
            PyList_SET_ITEM(py_list, i, item);
        }

        return py_list;
    }
    PyObject* lines_no_changes(PyObject* node=nullptr){
        PyList to_visit = (node == nullptr) ? PyList{source_node} : PyList{node};
        while(!to_visit.empty()){ 

            node = to_visit.back();
            to_visit.pop_back();
            if(node == NULL || node==nullptr || node == Py_None){
                continue;
            }
            if (isinstance(node, ast_types["If"])){
                PyObject* test_value = PyObject_GetAttrString(node, "test");
                if(pure_expression(test_value)){
                    handle_if_while_test(test_value, get_ast_attr("If"));
                }
                handle_if_for_while_body(node);
            }
            else if(isinstance(node, ast_types["While"])){
                PyObject* test_value = PyObject_GetAttrString(node, "test");
                if (pure_expression(test_value)){
                    handle_if_while_test(test_value, get_ast_attr("While"));
                }
                handle_if_for_while_body(node);
            }
            else if(isinstance(node, ast_types["For"])){
                handle_if_for_while_body(node);
            }
            else if(PyObject_IsInstance(node, stmt) && pure_expression(node)){
                out_not_changes.push_back(node);
            };
            if(isinstance(node, {stmt, ast_types["Module"]})){
                extend_vector_iter_child_nodes(to_visit, node);
            }
        }
        PyObject* to_return = vector_to_pylist(out_not_changes);
        return to_return;
    }


    LineFilter(PyObject* file_path_obj, PyObject* code_str_obj, PyObject* known_pure_functions_obj)
        : source_node(parse_code(get_code_str(file_path_obj, code_str_obj))),
        known_pure_functions([&]{
            std::unordered_set<PyObject*> pure_funcs = to_unordered_set(known_pure_functions_obj);
            _find_pure_funcs(source_node, pure_funcs);  // resolutions is empty here — OK, just conservative
            return pure_funcs;
        }())
    {
        // Now recompute resolutions for real, now that known_pure_functions is complete
        resolutions = build_call_resolutions(source_node, known_pure_functions);
    }
}; 

// This makes it python importable. Change later if the other uses are just also in c++ 
PYBIND11_MODULE(linefilter, m) {
    ast = PyImport_ImportModule("ast");  // runs once, at import time

    py::class_<LineFilter>(m, "LineFilter")
        .def(py::init([](py::object path, py::object code, py::object known_pure) {
            return new LineFilter(path.ptr(), code.ptr(), known_pure.ptr());
        }), py::arg("path") = py::none(), py::arg("code") = py::none(), py::arg("known_pure_functions") = py::none())
    .def("lines_no_changes", [](LineFilter& self, py::object node) -> py::object {
        PyObject* raw_node = node.is_none() ? nullptr : node.ptr();
        PyObject* result = self.lines_no_changes(raw_node);
        if (!result) {
        throw py::error_already_set();  // propagate whatever PyErr was set (e.g. SystemError from vector_to_pylist)
    }
    return py::reinterpret_steal<py::object>(result);  // we own this new reference — steal it
    }, py::arg("node") = py::none());
}