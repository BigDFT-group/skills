---
name: futile-api-user
description: Use this skill when the user wants to call the Futile API, understand public interfaces, or integrate Futile utilities as a library. Do not use it for source maintenance, CI debugging, or internal refactoring.
license: GPL-3.0-or-later
---

<!--
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Skill: Futile API User

Futile supplies BigDFT's kinds, tracked allocation, storage utilities, dictionaries,
YAML, errors and MPI wrappers. These are the reviewed integration contracts from
!431, not the signatures of every older installed version. Inspect the installed
module interfaces when supporting an older library. Source maintenance belongs
in the maintainer role; this skill guides callers.

## Kinds, counts and storage

Use `f_precisions` kinds rather than numeric kind literals. Concrete families
include fixed-width integers `f_int8`, `f_short`, `f_integer`, `f_long`, real
`f_simple`, `f_double`, `f_long_double`, corresponding complex kinds, and logical
`f_byte`/`f_logical`. `f_byte` is logical storage compatible with C bool, not an
integer byte. `f_size_t` expresses sizes/bytes and `f_address` expresses addresses;
these semantic aliases do not add data-type overload families.

`f_size` counts elements; `f_sizeof` counts payload C bytes. Both return
`integer(f_size_t)`, are pure, and are available through `f_utils` or `futile`.
The defining modules are `f_size_module` and `f_sizeof_module` in flib;
`f_sizeof` is no longer imported only from `f_precisions`.

- Scalars count as one element, including zero-length strings.
- `f_size('abc')` is one; `f_sizeof('abc')` is three on supported C-character platforms.
- Arrays with a zero extent have zero elements/bytes; noncontiguous sections
  count payload, not stride gaps. Supported ranks are zero through seven.
- Positive intermediate products must fit the signed Fortran `f_size_t`.
  The pure inquiries do not throw, terminate, or provide an overflow status.
  On signed 64-bit sizes the byte-result boundary is 8 EiB, well beyond normal
  allocations. Widen operands before arithmetic, not after an overflowing product.

## Owned allocations and borrowed views

Initialize Futile before using its tracked allocators. Prefer `f_malloc` or
`f_malloc0` for allocatables and `f_malloc_ptr`/`f_malloc0_ptr` for owned pointers.
Free the owner exactly once with the corresponding Futile free routine before
finalizing; implicit Fortran cleanup does not maintain Futile's allocation ledger.
Use `f_malloc_str`/`f_free_str` for supported dynamic character arrays.

```fortran
use futile
real(f_double), allocatable, target :: owner(:,:)
real(f_double), pointer :: flat(:)
integer(f_size_t) :: nelems, nbytes
call f_lib_initialize()
owner = f_malloc([2,3], id='owner')
flat => f_subptr(owner)
nelems = f_size(owner)
nbytes = f_sizeof(owner)
flat = 1.0_f_double                 ! writes the owner
nullify(flat)
call f_free(owner)
call f_lib_finalize()
```

`f_subptr` always returns a borrowed rank-one view with the source type/kind
and, for character sources, its element length. Its persistent contiguous
TARGET/POINTER owner must outlive the view. Never free or deallocate a view.
Nullify aliases before freeing owners; expressions/temporaries are unsuitable owners.

Use keyword window controls: `n` (or legacy `size`), `shape`, or `region` are
exclusive. `shape` selects a product of extents; it does not change result rank.
`from` is a one-based flattened element offset, independent of owner lower bounds;
`lbound` changes the result's lower bound only. `region` excludes `from`.
The legacy scalar keyword `ptr_addr` denotes a typed buffer start, not a numeric address.
Scalars need an explicit window and caller-guaranteed backing capacity.

An explicit zero window returns null. An implicit whole view of an actual empty
array is associated and zero-sized, with no ownership. A zero-length shape vector
has product one; a shape containing zero has product zero. Guard null views before
passing them as array arguments or remapping them. Shaped views use native remapping:

With the owner still allocated, declare `real(f_double), pointer :: table(:,:)`
and remap:

```fortran
flat => f_subptr(owner, shape=[2,3])
if (associated(flat)) table(1:2,1:3) => flat
```

`f_subptr2` remains compatible but deprecated. `f_subptr_str` flattens scalar strings
or character arrays to borrowed `character(len=1)` storage units. It includes blanks
and embedded NULs, inserts no terminator, and uses character units for every selector.
An implicit zero-character payload gives an associated empty view, not a C string
address. Supply an actual NUL and a nonempty address before calling C string APIs.

## Storage copies and comparison errors

`f_memcpy(dest=...,src=...,n=...)` performs raw storage transfer, not numeric or
ASCII conversion. Its typed interface supports equal-rank same-kind arrays,
scalar/array pairs and rank-one/other-rank pairs; other rank changes use `f_subptr`.
Scalar/scalar buffer starts support mixed ABI kinds. Unsupported combinations
are compile-time errors. Ordinary calls require no FYPP installation.

- `n` counts source elements, including whole nonunit-length scalar strings.
- Array sources default to their whole payload. Scalar source/array destination
  can infer `n` from destination bytes only when divisible by source element width.
- Two scalar starts require `n`; callers guarantee both backing capacities.
- `f_memcpy_bytes` accepts scalar starts and mandatory `integer(f_size_t)`
  `nbytes`, including partial-element copies. A numeric integer address is still
  integer data, not an automatically dereferenced pointer.
- Copies use memmove semantics for overlap. Zero-byte copies obtain no data
  address. Known capacities/contiguity and count errors are checked before writing.
  TARGET permits internal C_LOC but does not make arbitrary actuals temporary-free.

Use `f_atoi`/`f_itoa` for explicit ASCII-code conversion (IACHAR/ACHAR), not raw
mixed character/integer copies. Numeric `f_maxdiff` error results are undefined
sentinels: catch/check the Futile error and use `f_is_undefined`, never interpret
zero as an error result. The logical fallback is false, with error status authoritative.

## MPI boundary kinds and lifetimes

Import `wrapper_MPI`. Public explicit counts and count/displacement vectors use
`integer(fmpi_count)` only. Configure selects usable MPI_COUNT_KIND or falls back
to `f_long`; the MPI_COUNT datatype handle is a different concept. Array forms
infer counts using the wide size API. Existing legacy backends still reject
out-of-range native counts before accessing payloads; the kind alone is not MPI-4
large-count transport support.

```fortran
use wrapper_MPI
! After normal Futile/MPI initialization:
call fmpi_allreduce(value, 1_fmpi_count, FMPI_SUM)
call fmpi_allreduce(send_array, op=FMPI_SUM, recvbuf=receive_array)
```

Keep large size/byte producers in `f_size_t`; convert a correctly computed value
at the wrapper boundary when its kind differs. A cast cannot repair earlier
native-integer overflow. Ranks/handles/requests retain their own kinds; RMA byte
sizes and file offsets are not ordinary element counts.

Count checks are local and add no validation collective. Caught local errors do
not recover peers; use consistent recovery or the application's MPI-aware fatal
handler. For nonblocking variable collectives, complete requests using
`fmpi_wait`/`fmpi_waitall`: these release retained native metadata. Caller count
vectors can be temporary/released after posting; payloads must stay valid until
completion. Empty nonblocking reductions return FMPI_REQUEST_NULL.

## Clipping and allocation metadata

`f_simplify` is pure elemental with symmetric positive/negative clipping. The
nonzero floor is intentional; `tiny=0` disables it. Invalid limits normalize
silently to documented defaults/bounds, preserving purity; NaNs propagate.

Aligned double-precision pointer allocation supports ranks one through six,
e.g. `info='{alignment: 64}'`. Free with `f_free_ptr`, not forced `cptr=.true.`:
when origin tracking is disabled, valid requests fall back to ordinary Fortran
allocation with a warning and lose the alignment guarantee. Empty/zero-alignment
requests also use ordinary storage. Shared requests need the configured SMPI
backend and tracking; fallback reasons are warned. Do not rely on their metadata
keys alone to choose a deallocator.

## Source references

In a suite checkout read `futile/doc/memory.rst`, `f_subptr.rst`, `f_subptr_str.rst`
and `mpi.rst`. Their source-driven examples and `tests/flib`/`tests/wrappers`
regressions define edge cases. `mpi-caller-sizing-audit.md` records the separate,
uncompleted application size-producer migration; do not assume all producers
became overflow-safe merely because the wrapper API is wide.
