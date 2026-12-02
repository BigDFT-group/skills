---
name: futile-maintainer
description: Use this skill when the user wants to write, modify, debug, or review BigDFT/Futile Fortran code using dictionaries, memory tracking, YAML I/O, error handling, timing, or MPI wrappers. Do not use it for simple Futile API usage tutorials, BigDFT input preparation, or CI-only log triage.
license: GPL-3.0-or-later
---

<!--
SPDX-License-Identifier: GPL-3.0-or-later

Portions adapted from william-dawson/bigdft-skills at commit 3ee7e78b2443da258e37c8e7b18b79c4b1af9b4a.
Source file: skills/futile/SKILL.md
Upstream plugin metadata declares license: MIT.
Adapted for the BigDFT-group/skills portable skill layout and relicensed here
under GPL-3.0-or-later with attribution preserved in NOTICE.md.
Portions adapted from BigDFT-group/BigDFT-Agents at commit aeee37c2006cd5894f28ad9ca6c6c3865561e022.
Source file: plugins/bigdft-dev/skills/bigdft-dev-futile/SKILL.md
-->

# Skill: Futile Maintainer

Futile is BigDFT's foundational Fortran utility library. It provides Python-like dictionaries, tracked memory allocation, YAML I/O, structured error handling, timing/profiling, and MPI wrappers. All BigDFT Fortran code uses these facilities.

This skill helps write correct Fortran code using futile conventions. When the user asks to write or modify Fortran code in the BigDFT codebase, apply these patterns.

## Program Structure

Every program or module using futile follows this skeleton:

```fortran
program my_program
  use futile
  implicit none

  ! Declarations...

  call f_lib_initialize()

  ! ... main code using futile facilities ...

  call f_lib_finalize()
end program
```

`f_lib_initialize()` sets up error handling, memory tracking, timing, and environment variables. `f_lib_finalize()` prints profiling reports and checks for memory leaks. Both are mandatory.

For subroutines/modules that are called from code already initialized, just `use futile` (or specific submodules) and skip init/finalize.

## Precision Kinds

`f_precisions` defines the Futile kind policy. Prefer the module names over raw `iso_c_binding` names in Futile public APIs. The ABI kinds are `f_int8`, `f_short`, `f_integer`, `f_long`, `f_simple`, `f_double`, `f_long_double`, `f_byte`, and `f_logical`. These are the concrete kinds for module procedures and overload families; Futile APIs that expose intrinsic scalar/array data should be available and tested for the relevant ABI kind family.

`f_short`, `f_integer`, and `f_long` are the canonical fixed-width integer names and map to `c_int16_t`, `c_int32_t`, and `c_int64_t`. `f_int8` maps to `c_int8_t`. Do not add parallel `f_int16`, `f_int32`, or `f_int64` aliases unless the project policy changes.

`f_byte` is a C-compatible logical kind and maps to `c_bool`; use it as `logical(f_byte)`, not as an integer byte kind. Use `f_logical = kind(.false.)` for default Fortran logical data.

Semantic kinds describe host-code intent and should not be used to define required module procedures without an availability or ABI check. The current semantic kinds are `f_quadruple`, `f_address`, and `f_size_t`: `f_quadruple` requests quadruple real precision when the processor supports it, `f_address` maps to `c_intptr_t`, and `f_size_t` maps to `c_size_t`.

## Reviewing low-level API repairs

Keep upstream repair commits and follow-up corrections distinct, with commit
references and rationale for intentional reversions. Compiler warning removal
does not establish API correctness or justify deleting unwired kind/rank
implementations that form part of a planned interface expansion.

Use bigdft-suite !429 (reviewed at revision
`3b10c6f263119127bf3074820672ffc95b215e47`) as a catalogue of pitfalls, not as
merged behavior: check the user's source revision before assuming its fixes
are present, and let the reviewed contracts below take precedence.

- Separate unused-code cleanup from behavior changes. Preserve arguments
  required by public, C, MPI, and real/fake backend interfaces.
- Distinguish raw storage transfer from numerical conversion. In particular,
  do not replace complex/real storage copies with real-part extraction without
  tracing the generic's callers and its count/stride units. The current
  `vcopy` overloads `copy_complex_real_simple`/`copy_complex_real_double`
  (`wrappers/linalg.f90`) pass complex storage to `SCOPY`/`DCOPY`, so they copy
  interleaved real/imaginary storage units; !429 proposed per-element
  real-part extraction instead. Only a caller audit can show which is intended.
- When errors can be caught, define function results and output state on
  early returns; callers must still check errors before using those results.
- State whether a size counts bytes, characters, or elements. Audit both
  scalar and array `f_sizeof` families before assuming their result kind.
  The reviewed size API returns `integer(f_size_t)` for both `f_sizeof`
  (bytes) and `f_size` (elements), across the supported scalar/array overloads.
  A scalar string is one element but occupies LEN character bytes. Array
  sections count payload, excluding stride gaps. Empty arrays have zero size.
  Widen extents before products. Positive intermediate/final products must
  fit f_size_t by caller precondition; the inquiries remain pure and perform
  no overflow termination or error reporting. Nonpositive extents yield zero.
  The limit for B-byte elements is
  `huge(0_f_size_t)/B`; Fortran's size-kind integer is signed even when C
  size_t is unsigned. Recompile downstream module users after changing result
  kinds, and test overflow with synthetic extents instead of huge allocations.
- Production scalar size inquiries use STORAGE_SIZE divided by the storage
  width of C_NULL_CHAR, not a hard-coded eight or a kind number. Array inquiries
  combine the scalar width with f_size and access no element. Keep independent
  operational f_loc address checks in regressions, not pure production queries.
- Keep C bindings at the exact C arity, value/reference convention, and kinds.
  Match the C prototype with `iso_c_binding` (`c_size_t` for `size_t`, `c_int`
  for `int`, `c_ptr` for pointers) and output `intent`. A fake backend must
  preserve the public interface and wrap a C allocator with its real prototype.
  Distinguish `f_address`, allocation sizes, legacy MPI integers, and
  `MPI_COUNT_KIND`; a wide integer alone does not enable MPI large-count calls.
- `logical(f_byte)` is C-compatible logical storage. Verify both MPI datatype
  size and permitted reduction operations, including in-place/out-of-place
  paths. Unspecified intent is not equivalent to `intent(inout)`; a constant
  input may be valid when a separate receive buffer is supplied.
- Document allocation ownership on every MPI rank. For `fmpi_gather_ptr`
  (`mpigathered_d2`), the payload exists only on root and non-root results are
  owned scratch allocations; every rank frees its result exactly once with
  `f_free_ptr`.
- Fortran does not promise short-circuit `.and.`/`.or.`. Guard substring,
  array, pointer, and optional-argument access with separate control flow.
- For `read_fraction_string`, reviewed behavior gives denominator errors
  precedence, then numerator errors, rejects a zero denominator, and retains
  `huge(1.0_f_double)` on failure. Callers must inspect the status.
- Do not silently replace `f_simplify`'s deliberate nonzero density floor with
  zero-preserving conversion. Its optional double-precision `tiny` and `huge`
  limits are symmetric magnitudes: `tiny=0` explicitly disables the floor.
  Positive nonzero limits clamp to normal simple-precision endpoints;
  negative/NaN limits use defaults, as does `huge=0`. Reversed lower bounds
  alias to the upper. Normalization is silent, pure and elemental. Input NaNs
  propagate and infinities saturate. Preserve signed-zero behavior and run
  the active `f_precisions_examples` boundary regression when changing this API.
- Aligned allocation currently covers double-precision pointers of ranks 1--6.
  `info='{alignment: 64}'` requests bytes; zero means ordinary allocation.
  Validate pointer/double alignment requirements in C, check size/padding and
  integer rounding in `f_size_t`, and check allocator status before association
  or tracking. Invalid alignment/overflow raises `ERR_INVALID_MALLOC`, while
  allocation failure raises `ERR_ALLOCATE`. Empty arrays use Fortran storage.
  Preserve origin tracking for C-owned allocations. With tracking/profiling
  disabled, valid aligned requests fall back to ordinary Fortran storage and
  warn; use f_free_ptr, never force cptr=.true. based on request metadata.
  Shared requests also fall back with a warning if SMPI was not configured.
  Diagnose allocation and deallocation depth consistently. Run `alignment_check`
  (`f_loc` address checks), `aligned_allocator_check` (backend failure tests),
  and the rendered alignment documentation checker. NaN-padding runs also
  require Futile's malloc shim through `LD_PRELOAD`.
- Regression harnesses that include private production source use `.F90`
  and preprocessor `#include`, so gcov records the actual include-search path.
  Ordinary Fortran INCLUDE can record a bare filename that gcovr cannot find
  from the test directory; `-fprofile-abs-path` alone does not repair it.
  Keep executable-documentation literal paths synchronized with filename case.
  Validate coverage collection without ignoring missing-source errors.
- Make pure inquiry results observable in regressions. Use representable
  synthetic extents for boundary tests; do not expect termination from a
  positive overflow outside the inquiry's documented precondition.
- `f_maxdiff` initializes numeric error results with the Futile undefined
  sentinel (`f_undefine`); never restore a zero error result. Catch and inspect
  `ERR_INVALID_COPY`, then use `f_is_undefined` for numeric values. Logical
  has no undefined sentinel and returns a documented `.false.` error fallback;
  the error status remains authoritative. Negative/excessive known counts are
  rejected, empty comparisons return zero without reading element one, and
  raw scalar-buffer capacities remain the caller's responsibility. Preserve
  the matching-count broadcast diagnostic used by CheSS; run `maxdiff_check`
  and the multi-rank `maxdiff_bcast_check` when changing this contract.
- Use the active `mpi_contracts_check` driver for focused wrapper contracts.
  Its `reductions` and `counts` groups share kind-aware assertions that abort
  the communicator on failure. Keep the historical disabled `mpi_check`
  separate. Validate one/two/three ranks, dtype widths, element counts,
  canaries, unchanged separate sends and request completion. Byte reductions
  use matching logical(f_byte) receives and MPI_BYTE bitwise operations.
  Preserve unspecified intent on multi-value inputs: constants are valid with
  irecvbuf. Extend counts with the production checked-conversion API and
  synthetic bounds when available; do not claim fake-MPI/large-count coverage
  prematurely. Empty nonblocking reductions return FMPI_REQUEST_NULL without
  touching payload storage. See tests/wrappers/mpi-contracts.md.

Run focused runtime regressions for repaired paths; an unrelated passing suite
pipeline or a disabled test is not coverage. Cover omitted MPI optional
arguments, multiple ranks including a nonzero root, and ownership/cleanup on
every rank. For conversions and allocation, exercise exact and undersized
capacities, long-kind values, signed/overflow/underflow cases, and malformed
numeric strings. Run serial/fake-MPI and real-MPI variants; use SimGrid checks
when changing its bindings or status handling. Keep proposed contracts distinct
from behavior already implemented on the target branch.

## Typed storage APIs and generation

The current interfaces are generated into flib modules and re-exported through
f_utils/futile: f_size_module, f_sizeof_module, f_memcpy_module and f_subptr_module.
Do not restore f_sizeof as an impure f_precisions address-difference generic.
FYPP is a maintainer tool, never an ordinary build dependency. Edit templates
and regenerate checked-in source/tests; run generate-sizeof.py,
generate-memcpy.py and generate-subptr.py with --check. ABI_DATA_TYPES in
fypp/futile.py and the target kind map determine unambiguous type/kind families;
semantic f_size_t/f_address/f_quadruple aliases do not create duplicate payload
families. Check actual target-kind aliases when porting to another compiler.

The typed f_memcpy supports equal-rank same-kind arrays, scalar/array pairs,
rank-one/other-rank pairs, and mixed-kind scalar starts. Other rank changes use
borrowed f_subptr views. n counts SOURCE elements; two scalar starts require it.
A scalar source/array destination can infer complete source elements from the
known destination capacity. f_memcpy_bytes requires f_size_t nbytes and scalar
starts. Both use memmove, check known capacities/contiguity before writing and
obtain no data address for zero bytes. TARGET enables internal C_LOC but does
not promise temporary-free passing of arbitrary actual expressions. Do not
restore mixed character/integer conversion overloads: ASCII helpers use
IACHAR/ACHAR explicitly at callers that need code conversion. When reviewing
older revisions that still have those overloads (as in bigdft-suite !429),
capacity is one integer element per character: compare against
`size(integer_array)`, not its byte size, which can hide an undersized buffer.
They convert character codes; numeric text needs string parsing.

f_subptr returns a borrowed rank-one view for ABI kinds/ranks 0--7. Its shape
selector chooses a count, not result rank; use native bounds remapping for a
multidimensional view. Scalars denote typed buffer starts, not integer addresses.
Explicit zero n/size/shape/region requests return null; an implicit whole empty
array returns an associated zero-size view. An empty shape vector has product
one. Guard null results before remapping or passing as ordinary arrays. Preserve
TARGET/POINTER owner lifetime, reject noncontiguous owners, and never free views.
f_subptr_str exposes character(len=1) units including blanks/NULs, with no
inserted terminator. f_subptr2 remains deprecated compatibility, not the preferred
reshape API. Validate generated matrices, subptr_edges/subptr_remap,
character_buffers_check and memcpy owner-write cases on the compilers affected.

## MPI counts and storage domains

All public explicit counts/count-displacement vectors use fmpi_count; no parallel
default-integer overload set is intended. Canonical m4/mpi-count.m4 chooses usable
MPI_COUNT_KIND or falls back to f_long with a notice, including serial builds.
Only mpi.F90 needs the preprocessed kind-selection include. A missing standard
kind must not stop configuration. MPI_COUNT is a datatype handle, not this kind.
Native MPI backends still use checked fmpi_integer conversions; no MPI-4 large-
count transport is promised. Counts are nonnegative, while datatype-extent
displacements can be signed. Windows/addresses/file offsets retain their domains.

Infer array sizes with f_size/f_sizeof as appropriate. Application producers
should use f_size_t for large sizes/bytes, then convert sound values at MPI
boundaries. Do not conceal earlier native overflow with a final INT call, or
blanket-widen bounded object counts, ranks or payload representations. The
separate producer audit is in doc/mpi-caller-sizing-audit.md and its inventories.

Validation is local and must add no MPI collective/fence before nonblocking
operations. Caught local errors do not recover peers. Nonblocking variable
collectives retain native metadata until fmpi_wait/fmpi_waitall; caller metadata
can be temporary but payloads must remain alive through completion. Preserve
zero-count null-request behavior. Run mpi_contracts_check and
mpi_count_kind_check, including synthetic overflow, signed displacements,
zero counts, initiation without peer participation and metadata lifetime, at
one/two/three ranks. Shared low-level arithmetic helpers belong in modules;
private-source include harnesses should not replace callable public test helpers.

## Suite-First Synchronization

When changing Futile from a BigDFT-suite checkout, follow the
`bigdft-suite-integration-maintainer` workflow: commit and push the bundled
suite view first, then let its `check_library` job validate and publish Futile
upstream. A direct Futile upstream change is only for reconciliation and must
be pulled back into the suite immediately.

Futile's `devel` branch is fast-forwarded from `upstream` by the library CI,
and the Launchpad PPA packages (`debian/`, `packaging/launchpad/`, checked by
the `debian-recipe` CI job) are built from that `devel`. For either flow,
see the "Library branches" and "Distribution packages" sections of
`bigdft-suite-integration-maintainer`.

## Build and Test

Futile is a subproject of the BigDFT suite. When Futile lives under the BigDFT source tree, do not configure or install it as a standalone package for validation. Use the `bigdft-installation` skill and the BigDFT `Installer.py`/jhbuild workflow, selecting the Futile module or Futile-specific tests as needed.

## Dictionaries

Futile dictionaries are the central data structure -- they map directly to YAML and Python dicts. They are pointer-based linked trees.

### Declaration

```fortran
type(dictionary), pointer :: dict, child, iter
```

Dictionaries **must** be declared as pointers.

### Creation and Cleanup

```fortran
! Empty dictionary
call dict_init(dict)

! From key-value pairs using .is. operator
dict => dict_new(['key1' .is. 'value1', 'key2' .is. 'value2'])

! From list items using .item. operator
dict => list_new([.item. 'first', .item. 'second', .item. 'third'])

! Cleanup -- frees all children recursively
call dict_free(dict)
```

### The // Operator (Key Access)

The `//` operator is the primary way to navigate and create dictionary entries. It returns a pointer to the child node, creating it if it doesn't exist:

```fortran
! Set values at any nesting depth
call set(dict // 'key', 'value')              ! string
call set(dict // 'key', 42)                   ! integer
call set(dict // 'key', 3.14d0)               ! double
call set(dict // 'key', .true.)               ! logical
call set(dict // 'key', (/1.0d0, 2.0d0/))    ! array
call set(dict // 'nested' // 'deep', 'val')   ! nested

! Access list items by index (0-based)
call set(dict // 0, 'first_item')
call set(dict // 1, 'second_item')
```

### Getting Values

Values are retrieved via assignment, which auto-converts types:

```fortran
character(len=256) :: sval
integer :: ival
real(f_double) :: dval
real(f_double), dimension(3) :: arr

sval = dict // 'key'              ! as string
ival = dict // 'key'              ! as integer
dval = dict // 'key'              ! as double
arr  = dict // 'array_key'        ! as array
```

Or explicitly:

```fortran
sval = dict_value(dict // 'key')  ! always returns string
```

### Querying

```fortran
! Check if key exists
if ('mykey' .in. dict) then ...
if ('mykey' .notin. dict) then ...
if (has_key(dict, 'mykey')) then ...

! Size
n = dict_len(dict)   ! number of items (for lists)
n = dict_size(dict)  ! number of keys (for mappings)

! Type testing
if (dict_isdict(dict // 'key')) then ...   ! is a nested dict?
if (dict_islist(dict // 'key')) then ...   ! is a list?
if (dict_isscalar(dict // 'key')) then ... ! is a scalar value?
```

### Iteration

```fortran
iter => dict_iter(dict)
do while(associated(iter))
  key = dict_key(iter)
  val = dict_value(iter)
  ! ... process ...
  iter => dict_next(iter)
end do
```

### Modification

```fortran
! Append to list
call add(dict, 'new_item')

! Remove key
call dict_remove(dict, 'key_to_remove')

! Pop (extract and remove)
child => dict .pop. 'key'
! ... use child ...
call dict_free(child)

! Deep copy
call dict_copy(dest, src)

! Merge (update dest with src values)
call dict_update(dest, src)
```

### Safe Access

```fortran
! .get. returns null if key missing (no error)
val = (dict .get. 'maybe_key')
```

## YAML Output

Futile can write structured YAML output directly from Fortran. This is used pervasively for logging and output. The output engine tracks indentation, nesting, and supports both **block style** (multi-line, human-readable) and **flow style** (compact, inline).

### Key-Value Pairs

```fortran
use yaml_output

call yaml_map('Label', value)     ! works for all types
call yaml_map('Energy', -42.5d0)
call yaml_map('Converged', .true.)
call yaml_map('Grid', (/0.4d0, 0.4d0, 0.4d0/))
call yaml_map('Name', 'water')

! With format control
call yaml_map('Energy', -42.5d0, fmt='(f12.6)')
```

`yaml_map` is a generic interface supporting scalars (integer, real, double, logical, character), 1D arrays (integer, double, character, logical), 2D arrays (integer, double), dictionaries, enumerators, and f_string types.

### Nested Mappings

```fortran
call yaml_mapping_open('Section')
  call yaml_map('key1', 'value1')
  call yaml_map('key2', 42)
  call yaml_mapping_open('Subsection')
    call yaml_map('nested_key', 3.14d0)
  call yaml_mapping_close()
call yaml_mapping_close()
```

Produces:
```yaml
Section:
  key1: value1
  key2: 42
  Subsection:
    nested_key: 3.14
```

### Sequences (Lists)

Each item in a sequence must be preceded by `yaml_sequence(advance='no')`:

```fortran
call yaml_sequence_open('Items')
  call yaml_sequence(advance='no')
    call yaml_mapping_open()
      call yaml_map('name', 'first')
      call yaml_map('value', 1)
    call yaml_mapping_close()
  call yaml_sequence(advance='no')
    call yaml_mapping_open()
      call yaml_map('name', 'second')
      call yaml_map('value', 2)
    call yaml_mapping_close()
call yaml_sequence_close()
```

Produces:
```yaml
Items:
- name: first
  value: 1
- name: second
  value: 2
```

### Flow Style (Compact Inline Output)

Flow style renders mappings as `{ }` and sequences as `[ ]` on a single line, similar to JSON. This is controlled by the `flow=.true.` parameter on `yaml_mapping_open`, `yaml_sequence_open`, and `yaml_dict_dump`.

#### Flow Mappings

```fortran
call yaml_mapping_open('Atom', flow=.true.)
  call yaml_map('symbol', 'O')
  call yaml_map('charge', 6)
  call yaml_map('mass', 15.999d0)
call yaml_mapping_close()
```

Produces:
```yaml
Atom: { symbol: O, charge: 6, mass:  15.99900000000000 }
```

Commas between entries are inserted automatically. The closing `}` is added by `yaml_mapping_close`.

#### Flow Sequences

```fortran
call yaml_sequence_open('Grid spacings', flow=.true.)
  call yaml_sequence(yaml_toa(0.4d0))
  call yaml_sequence(yaml_toa(0.4d0))
  call yaml_sequence(yaml_toa(0.4d0))
call yaml_sequence_close()
```

Produces:
```yaml
Grid spacings: [  0.4000000000000000,  0.4000000000000000,  0.4000000000000000 ]
```

#### Arrays Auto-Detect Flow

When you pass an array to `yaml_map`, it automatically chooses flow style if the formatted result fits on one line (within the 95-character limit), or block style if it doesn't:

```fortran
call yaml_map('Short', (/1.0d0, 2.0d0, 3.0d0/))
! Output: Short: [  1.000000000000000,  2.000000000000000,  3.000000000000000 ]

call yaml_map('Long', very_large_array)
! Output switches to block:
! Long:
!   -  1.000000000000000
!   -  2.000000000000000
!   ...
```

#### Nesting Flow Inside Block

Flow can be used selectively for inner structures while the outer structure remains in block style:

```fortran
call yaml_mapping_open('Calculation')
  call yaml_map('Method', 'PBE')
  call yaml_mapping_open('Cell', flow=.true.)
    call yaml_map('a', 10.0d0)
    call yaml_map('b', 10.0d0)
    call yaml_map('c', 20.0d0)
  call yaml_mapping_close()
  call yaml_map('Converged', .true.)
call yaml_mapping_close()
```

Produces:
```yaml
Calculation:
  Method: PBE
  Cell: { a:  10.00000000000000, b:  10.00000000000000, c:  20.00000000000000 }
  Converged: Yes
```

Once inside a flow context, all nested structures remain in flow style until the flow-level mapping or sequence is closed.

### Comments and Formatting

```fortran
call yaml_comment('This is a comment')           ! # This is a comment
call yaml_comment('Section Header', hfill='~')   ! fills line with ~
call yaml_comment('Separator', hfill='=')         ! fills line with =
call yaml_newline()                               ! blank line

! Tabbing for column alignment
call yaml_map('Energy', etot, tabbing=40)         ! colon at column 40
```

### Documents

```fortran
call yaml_new_document()    ! starts a new YAML document (---)
! ... content ...
call yaml_release_document()
```

### Output Streams

By default, YAML goes to stdout. You can redirect to a file unit:

```fortran
call yaml_set_stream(unit=unt, filename='output.yaml')
! ... all subsequent yaml_* calls go to this unit ...
call yaml_close_stream(unit=unt)
```

All `yaml_*` routines accept an optional `unit=` parameter to target a specific stream.

### Advance Control

The `advance` parameter controls whether a newline is appended:
- `advance='yes'` (default in block mode): end with newline
- `advance='no'` (default in flow mode): continue on same line

In flow mode, advance automatically defaults to `'no'` so everything stays on one line. In block mode, it defaults to `'yes'`.

### Number Formatting Defaults

| Type | Default Format | Example |
|------|---------------|---------|
| Integer | `(i0)` | `42` |
| Real (single) | `(1pe18.9)` | `4.200000000E+01` |
| Real (double) | `(1pg26.16e3)` | `42.00000000000000` |
| Logical | Yes/No | `Yes` |

Override with `fmt=`:
```fortran
call yaml_map('Energy', etot, fmt='(f12.6)')    ! -42.500000
call yaml_map('Coord', x, fmt='(es10.3)')       ! 1.234E+00
```

### Dumping a Dictionary as YAML

```fortran
call yaml_dict_dump(dict)                     ! to stdout, block style
call yaml_dict_dump(dict, unit=unt)           ! to file unit
call yaml_dict_dump(dict, flow=.true.)        ! compact flow style
call yaml_dict_dump(dict, verbatim=.true.)    ! with debug comments
```

When `flow=.true.`, `yaml_dict_dump` uses intelligent auto-detection: small leaf-level dictionaries (1-5 scalar entries) are rendered inline as `{ }`, while larger or nested structures remain in block style.

**Note:** `yaml_dict_dump` writes into the current YAML stream. If called inside an already-open mapping, the output merges into that context. For clean standalone output, call it outside of any open mapping/sequence.

## YAML Parsing

### From File

```fortran
use yaml_parse

type(dictionary), pointer :: dict
call yaml_parse_from_file(dict, 'input.yaml')
! ... use dict ...
call dict_free(dict)
```

### From String

```fortran
character(len=*), parameter :: yaml_str = &
  "key1: value1" // char(10) // &
  "key2: 42" // char(10) // &
  "nested:" // char(10) // &
  "  key3: hello"

call yaml_parse_from_string(dict, yaml_str)
```

### Quick Load

```fortran
dict => yaml_load("key1: value1, key2: 42")
```

## Memory Allocation

Futile uses tracked, profiled allocation for ordinary dynamically sized work
buffers, including regression fixtures and executable documentation examples.
Prefer `f_malloc`/`f_malloc0` for allocatables and `f_malloc_ptr`/`f_malloc0_ptr`
when pointer ownership is actually needed. Pair them with `f_free` or
`f_free_ptr` before finalization or scope exit: automatic Fortran deallocation
does not perform Futile's bookkeeping. Give each allocation a useful `id=`.
Character arrays use `f_malloc_str` and matching `f_free_str`.

Keep the original storage contract when migrating fixtures: preserve kind,
shape, zero extents, explicit lower bounds, initialization, TARGET/ASYNCHRONOUS
attributes, and borrowed-versus-owned lifetimes. For example, a zero-based
count vector can use `counts = f_malloc(0.to.nranks-1,id='counts')`; assert its
bounds in the regression. Zero-sized arrays are not a reason to bypass Futile.
Fixed-size local arrays and automatic arrays need not become heap allocations.

Retain direct `allocate`/`deallocate` only for a concrete reason, documented at
the statement: the test intentionally exercises raw allocation or purge-only
ownership; the object type/rank has no supported allocator overload; or an
independent low-level benchmark deliberately excludes the allocator/profiler
stack. Missing initialization alone is not an exception for new ordinary tests:
use the normal `f_lib_initialize`/finalization lifecycle. Do not combine tracked
allocation with legacy `memocc` accounting or purge the database twice. Do not
rewrite a low-level ownership test so it stops testing the original path.

When reviewing new tests, audit executable allocation and cleanup statements,
including non-default bounds and error exits. Validate that tracked buffers
are released once and that moving to tracked allocation preserves the tested
results. Apply this rule to code being changed; do not blindly replace raw
allocation throughout unrelated legacy code or remove commented API blueprints.

### Basic Allocation

```fortran
real(f_double), dimension(:), allocatable :: arr
real(f_double), dimension(:,:), allocatable :: mat
integer, dimension(:), pointer :: iptr

! Allocate with tracking
arr = f_malloc(1000, id='arr')

! Allocate and zero-initialize
arr = f_malloc0(1000, id='arr')

! Multi-dimensional
mat = f_malloc((/100, 200/), id='mat')

! Pointer allocation
iptr = f_malloc_ptr(500, id='iptr')
iptr = f_malloc0_ptr(500, id='iptr')  ! zero-initialized

! Custom bounds
arr = f_malloc(1.to.100, id='arr')
mat = f_malloc((/0.to.99, 1.to.50/), id='mat')

! Deallocation
call f_free(arr)
call f_free(mat)
call f_free_ptr(iptr)
```

The `id=` parameter names the array for profiling reports. Always provide it.

### Supported Types and Ranks

Allocator coverage depends on intrinsic type, kind, rank and pointer versus
allocatable storage; it is not a universal type-by-rank matrix. Inspect the
public generic before declaring a case unsupported. Common families include:
- `integer(f_integer)`, `integer(f_long)`
- `real(f_simple)`, `real(f_double)`
- `complex(f_double)`
- `logical`
- `character(len=*)`

Use futile kind parameters (`f_integer`, `f_long`, `f_double`, `f_simple`) from `f_precisions`.

### Routine-Level Profiling

```fortran
subroutine my_computation(n)
  use futile
  implicit none
  integer, intent(in) :: n
  real(f_double), dimension(:), allocatable :: work

  call f_routine(id='my_computation')

  work = f_malloc(n, id='work')
  ! ... compute ...
  call f_free(work)

  call f_release_routine()
end subroutine
```

`f_routine`/`f_release_routine` bracket a scope for memory and timing profiling. The profiling report at finalization groups allocations by routine.

### Utility Operations

```fortran
call f_zero(arr)                    ! zero-fill
call f_memcpy(dest=dst, src=src)    ! copy arrays
diff = f_maxdiff(arr1, arr2)        ! max element difference
nbytes = f_sizeof(arr)              ! size in bytes
addr = f_loc(arr)                   ! memory address
```

## Error Handling

Futile provides structured error handling with a try-catch pattern.

### Defining Errors

```fortran
integer :: ERR_MY_ERROR

call f_err_define( &
  err_name='ERR_MY_ERROR', &
  err_msg='Description of what went wrong', &
  err_action='Suggested recovery action', &
  err_id=ERR_MY_ERROR)
```

### Raising Errors

```fortran
! Conditional raise (most common pattern)
if (f_err_raise(n < 0, 'n must be non-negative', err_id=ERR_MY_ERROR)) return

! Unconditional throw
call f_err_throw('Something failed', err_id=ERR_MY_ERROR)
```

`f_err_raise` returns `.true.` if the error was raised, so the `if (...) return` pattern propagates the error to the caller.

### Checking and Retrieving Errors

```fortran
! Check if any error occurred
if (f_err_check()) then ...

! Check for specific error
if (f_err_check(err_id=ERR_MY_ERROR)) then ...
if (f_err_check(err_name='ERR_MY_ERROR')) then ...

! Get last error
ierr = f_get_last_error(msg)

! Pop error from stack
call f_err_pop(err_id=ierr, add_msg=msg)

! Count errors
n = f_get_no_of_errors()
```

### Try-Catch Pattern

```fortran
type(dictionary), pointer :: exceptions

call f_err_open_try()

  ! Code that might raise errors
  call risky_operation()

call f_err_close_try(exceptions)

if (associated(exceptions)) then
  ! Handle errors -- exceptions is a dictionary of errors
  call yaml_dict_dump(exceptions)
  call dict_free(exceptions)
end if
```

Try blocks can be nested. Each level captures errors independently.

### Error Callbacks

```fortran
! Set custom handler
call f_err_set_callback(my_handler)
! ... code that might error ...
call f_err_unset_callback()

! Override severe error behavior (default: abort)
call f_err_severe_override(my_severe_handler)
! ... code ...
call f_err_severe_restore()
```

## Timing and Profiling

### Defining Categories

```fortran
integer :: TCAT_MY_OPERATION

call f_timing_category_group('MyModule', 'Description of timing group')
call f_timing_category('My Operation', 'MyModule', &
     'What this operation does', TCAT_MY_OPERATION)
```

### Timing Code Sections

```fortran
! Method 1: Profile scope
call f_profile(TCAT_MY_OPERATION)
! ... timed code ...
call f_profile_end(TCAT_MY_OPERATION)

! Method 2: Manual timing
call f_timing(TCAT_MY_OPERATION, 'ON')
! ... timed code ...
call f_timing(TCAT_MY_OPERATION, 'OF')
```

### Wall Clock

```fortran
integer(f_long) :: t0, t1

t0 = f_time()                              ! nanoseconds
! ... work ...
t1 = f_time()
call yaml_map('Elapsed (s)', real(t1 - t0, f_double) * 1.d-9)
call yaml_map('Elapsed', f_humantime(t1 - t0))  ! human-readable
```

## MPI Wrappers

### Initialization

```fortran
use wrapper_MPI

call mpiinit()
iproc = mpirank()
nproc = mpisize()
```

### MPI Environment Type

```fortran
type(mpi_environment) :: mpi_env

call mpi_environment_set(mpi_env, MPI_COMM_WORLD)
! mpi_env%iproc, mpi_env%nproc available
```

### Collective Operations

```fortran
! Allreduce (sum)
call fmpi_allreduce(buffer, op=FMPI_SUM)

! Allreduce into specific destination
call fmpi_allreduce(sendbuf, op=FMPI_SUM, recvbuf=recvbuf)

! Barrier
call fmpi_barrier()

! Get communicator
comm = fmpi_comm()
```

Explicit counts use integer(fmpi_count), e.g. `1_fmpi_count`. Array forms infer
wide sizes. Complete nonblocking requests through fmpi_wait/fmpi_waitall so
retained native metadata is released. Count checking adds no MPI communication.

### Changing the Wrappers

- Resolve optional `comm` and `tag` arguments into local defaults before
  passing them to raw MPI calls, e.g. `mpi_comm = fmpi_comm(comm)`.
- Use `FMPI_STATUS_IGNORE` for single-status calls such as `MPI_WAIT` and
  `MPI_RECV`; `FMPI_STATUSES_IGNORE` is for status arrays (`MPI_WAITALL`).
- Raw `MPI_REDUCE` takes the root rank before the communicator.
- Match send and receive element types (byte reductions use
  `logical(f_byte)` for both buffers). Operands that a multi-scalar reduction
  actually modifies must be writable variables, including optional ones;
  inputs with a separate `irecvbuf` may still be constants (see above).

### Fake MPI

When compiled without MPI, futile provides `MPIfake` with no-op stubs so serial code compiles without `#ifdef` guards.

## String Utilities

### YAML String Conversion

```fortran
use yaml_strings

character(len=256) :: s

s = yaml_toa(42)           ! integer to string: "42"
s = yaml_toa(3.14d0)       ! double to string: " 3.140000000000000"
s = yaml_toa(.true.)       ! logical to string: "Yes"
s = yaml_toa((/1,2,3/))   ! array to string: "[ 1, 2, 3 ]"

! With custom format
s = yaml_toa(3.14d0, fmt='(f6.2)')   ! " 3.14"
```

`yaml_toa` supports integer, long integer, real, double, logical, complex, character, and 1D arrays of integer, double, and logical. The result is a trimmed string (max 95 characters). For arrays, it produces a flow-style `[ ... ]` string. Useful for constructing formatted strings or passing to `yaml_sequence`.

### String Operations

```fortran
! Concatenation with type conversion (// operator overloaded)
s = 'Value is ' // yaml_toa(42)

! Case-insensitive comparison
if ('PBE' .eqv. 'pbe') then ...

! Copy (handles length mismatch safely)
call f_strcpy(dest, src)
```

## Precision Types

Always use futile's portable kind parameters:

```fortran
use f_precisions

integer(f_integer) :: i        ! 32-bit integer
integer(f_long) :: li          ! 64-bit integer
real(f_simple) :: r            ! single precision
real(f_double) :: d            ! double precision
```

Choose the kind before evaluating arithmetic: `16_f_long**k` avoids
default-kind overflow that a later `int(16**k, kind=f_long)` cannot repair.
Keep element counts, byte sizes, and alignment calculations distinct.

## Enumerators

Futile enumerators associate strings with integers:

```fortran
use f_enums

type(f_enumerator) :: method

method = f_enumerator('FIRE', 1, null())

! Compare with integer or string
if (method == 1) then ...
if (method == 'FIRE') then ...

! Convert
ival = toi(method)    ! to integer
sval = toa(method)    ! to string
```

## Reference Counting

For objects that need shared ownership:

```fortran
use f_refcnts

type(f_reference_counter) :: ref

ref = f_ref_new('my_object')
if (f_associated(ref)) then ...
call f_unref(ref, count)    ! decrement, get remaining count
call f_ref_free(ref)        ! release when count reaches 0
```

## Common Patterns in BigDFT Code

### Input Variable Processing

BigDFT reads input as YAML into a dictionary, then extracts values:

```fortran
type(dictionary), pointer :: dict, input

call yaml_parse_from_file(dict, 'input.yaml')

! Extract with defaults
if ('dft' .in. dict) then
  hgrid = dict // 'dft' // 'hgrids'
end if
```

### Logging with YAML

All BigDFT output uses YAML formatting for machine-readable logs:

```fortran
call yaml_mapping_open('Ground State Energy')
  call yaml_map('Total Energy (Ha)', etot)
  call yaml_map('Converged', gnrm < gnrm_cv)
  call yaml_map('Iterations', iter)
call yaml_mapping_close()
```

### Typical Subroutine Pattern

```fortran
subroutine my_bigdft_routine(n, input_dict, result)
  use futile
  implicit none
  integer, intent(in) :: n
  type(dictionary), pointer, intent(in) :: input_dict
  real(f_double), intent(out) :: result
  !local
  real(f_double), dimension(:), allocatable :: work
  integer :: TCAT_WORK

  call f_routine(id='my_bigdft_routine')

  ! Timing
  call f_timing_category('Work', 'MyModule', 'Main work', TCAT_WORK)
  call f_profile(TCAT_WORK)

  ! Allocation
  work = f_malloc(n, id='work')

  ! Read parameters from input dictionary
  if ('threshold' .in. input_dict) then
    threshold = input_dict // 'threshold'
  else
    threshold = 1.d-4  ! default
  end if

  ! ... computation ...

  ! Cleanup
  call f_free(work)
  call f_profile_end(TCAT_WORK)
  call f_release_routine()
end subroutine
```

## Quick Reference

| Task | Code |
|------|------|
| Init library | `call f_lib_initialize()` |
| Finalize library | `call f_lib_finalize()` |
| Create dict | `call dict_init(d)` / `d => dict_new(...)` |
| Free dict | `call dict_free(d)` |
| Set value | `call set(d // 'key', value)` |
| Get value | `val = d // 'key'` |
| Key exists? | `if ('key' .in. d)` |
| Iterate | `it => dict_iter(d); do while(associated(it)); it => dict_next(it); end do` |
| Allocate | `arr = f_malloc(n, id='arr')` |
| Allocate+zero | `arr = f_malloc0(n, id='arr')` |
| Free | `call f_free(arr)` |
| Alloc pointer | `ptr = f_malloc_ptr(n, id='ptr')` |
| Free pointer | `call f_free_ptr(ptr)` |
| Profile routine | `call f_routine(id='name')` ... `call f_release_routine()` |
| Raise error | `if (f_err_raise(cond, 'msg', err_id=E)) return` |
| Try-catch | `call f_err_open_try()` ... `call f_err_close_try(exc)` |
| YAML output | `call yaml_map('key', value)` |
| YAML section | `call yaml_mapping_open('S')` ... `call yaml_mapping_close()` |
| YAML flow map | `call yaml_mapping_open('S', flow=.true.)` ... `call yaml_mapping_close()` |
| YAML flow seq | `call yaml_sequence_open('L', flow=.true.)` ... `call yaml_sequence_close()` |
| Parse YAML | `call yaml_parse_from_file(d, 'file.yaml')` |
| Timer | `t0 = f_time()` ... `elapsed = f_time() - t0` |
| Profile timing | `call f_profile(cat_id)` ... `call f_profile_end(cat_id)` |
| MPI allreduce | `call fmpi_allreduce(buf, op=FMPI_SUM)` |

## Compiling Against Futile

After building BigDFT (or just futile), use pkg-config:

```bash
source <build-dir>/install/bin/bigdftvars.sh

# Compile a standalone program
mpifort -o myprogram myprogram.f90 \
  -I$(pkg-config --variable=includedir futile) \
  $(pkg-config --cflags --libs futile)
```

The `includedir` flag is needed because `futile.mod` is in `<prefix>/include/` while pkg-config's `--cflags` points to `<prefix>/include/futile/` (which contains C headers). Both include paths are required.

For a Makefile:

```makefile
FC = mpifort
INCDIR = $(shell pkg-config --variable=includedir futile)
FCFLAGS = -O2 -fopenmp -I$(INCDIR) $(shell pkg-config --cflags futile)
LDFLAGS = $(shell pkg-config --libs futile)

%: %.f90
	$(FC) $(FCFLAGS) -o $@ $< $(LDFLAGS)
```
