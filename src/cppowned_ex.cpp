//--------------------------------------------------------------------------
// Helpers for objects that wx owns and deletes itself, such as sizer and menu
// items. SIP only invalidates a wrapper when the object was constructed from
// Python, because only then is its derived class (whose destructor does the
// invalidating) instantiated. So instead of letting wx create these objects,
// methods like wxSizer::Add(window) create them through their Python class and
// pass them on to the overload that takes the object itself. See
// https://github.com/wxWidgets/Phoenix/issues/2931
//--------------------------------------------------------------------------

// Create an instance of td by calling its Python class with ctorArgs (whose
// reference is stolen). C++ holds a reference to the new wrapper so that later
// calls returning the object find this same wrapper, and the derived class's
// destructor releases it when wx deletes the object.
void* wxPyCreateCppOwned(const sipTypeDef* td, PyObject* ctorArgs)
{
    if (!ctorArgs)
        return NULL;
    PyObject* wrapper = PyObject_CallObject((PyObject*)sipTypeAsPyTypeObject(td), ctorArgs);
    Py_DECREF(ctorArgs);
    if (!wrapper)
        return NULL;
    void* cpp = sipGetAddress((sipSimpleWrapper*)wrapper);
    sipTransferTo(wrapper, Py_None);
    Py_DECREF(wrapper);
    return cpp;
}


// Transfer ownership of wrapper, an object that was passed to a method of
// owner, if owner accepted it. Objects created from Python are kept alive as
// in wxPyCreateCppOwned, others are just associated with owner. Steals the
// reference to wrapper.
void wxPyTransferToCppOwner(PyObject* wrapper, PyObject* owner, bool accepted)
{
    if (!wrapper)
        return;
    if (accepted) {
        if (sipIsDerivedClass((sipSimpleWrapper*)wrapper))
            sipTransferTo(wrapper, Py_None);
        else
            sipTransferTo(wrapper, owner);
    }
    Py_DECREF(wrapper);
}
