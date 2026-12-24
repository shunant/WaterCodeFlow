# this would just protect the variables on its own.... 

import ctypes, ctypes.util, mmap 
import sys 
import gc 
import os 

PROT_READ = 0x1 # this is the code for protection read(had to google it)
PROT_WRITE = 0x2 # This is the code for write only
PAGE_SIZE = mmap.PAGESIZE #size of a page, generally 4096 bytes 
_libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno = True) # loads the c lib as mprotect is part of c not python 



def get_size(obj):

    _getsizeof = sys.getsizeof
    _getrefrents = gc.get_referents 

    seen = set()
    stack = [obj]
    total_size = 0 
    while stack:
        curr = stack.pop()
        obj_id = id(curr)
        if obj_id in seen:
            continue 
        
        seen.add(obj_id)
        total_size+=_getsizeof(curr)
        stack.extend(_getrefrents(curr))
    return total_size

def _page_range(obj):

    addr = ctypes.addressof(ctypes.c_char.from_buffer(obj)) # get the address of obj
    size = get_size(obj)
    page_base = addr - (addr % PAGE_SIZE) # get the base addr of page 
    prot_len = addr - page_base + size
    protect_len = (prot_len+PAGE_SIZE -1 ) // PAGE_SIZE*PAGE_SIZE
    return page_base, protect_len

def lock(obj):
    pb, ln = _page_range(obj)

    if _libc.mprotect(
        ctypes.c_void_p(pb),
        ctypes.c_size_t(ln),
        PROT_READ
    ) != 0:
        print("Failed to lock the variable")

    return pb, ln

def unlock(obj):
    if _libc.mprotect(
        ctypes.c_void_p(page_base),
        ctypes.c_size_t(length),
        PROT_READ | PROT_WRITE
    ) != 0:
        print("Failed to unlock the object")

def is_isolate(obj, threshold = 128_000):
    size = get_size(obj)
    return size >= threshold
