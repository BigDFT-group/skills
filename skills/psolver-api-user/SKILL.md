---
name: psolver-api-user
description: Use this skill when the user wants to call the PSolver API, understand public interfaces, prepare input data, or integrate PSolver as a library. Do not use it for source maintenance, CI debugging, internal refactoring, or performance-kernel optimization.
license: GPL-3.0-or-later
---

<!--
SPDX-License-Identifier: GPL-3.0-or-later
-->

# Skill: PSolver API User

PSolver is BigDFT's Fortran Poisson/generalized-Poisson library. It overwrites
input density with the potential and supports free, periodic, surface and wire
boundary conditions, implicit solvation, MPI and optional accelerated backends.
Use this role for callers; implementation and build failures have separate roles.
These contracts include the reviewed !432 and !437 integration.

## Lifecycle and array contracts

Initialize Futile and the application's MPI environment before constructing a
kernel. The usual sequence, with inputs already constructed, is:

```fortran
use Poisson_Solver
! kernel, dict, dom, ndims and hgrids have their documented types.
kernel = pkernel_init(iproc, nproc, dict, dom, ndims, hgrids)
call pkernel_set(kernel)
call PS_set_options(kernel, global_data=.false., verbose=.false.)
call Electrostatic_Solver(kernel, rhopot, energies)
call pkernel_free(kernel)
```

`pkernel_init` constructs metadata; `pkernel_set` builds the FFT/kernel data.
Allocate `rhopot` according to the kernel's geocode, global/distributed mode and
allocation metadata; inspect `PS_dim4allocation` rather than guessing a physical
mesh shape. Use Futile allocators for normal dynamic work buffers and free their
owners after all views/operations complete. Preserve a density copy if needed
later: solving overwrites `rhopot`.

`Electrostatic_Solver(kernel,rhov,energies,pot_ion,rho_ion,ehartree)` has optional
energy/external-potential/external-density arguments; inspect its source interface
for intent and exact layout. Do not present unknown layouts as interchangeable
flat arrays. `PS_set_options` controls global data, stress, cavity updates and
input guesses before solving.

The compatibility wrapper is
`H_potential(datacode,kernel,rhopot,pot_ion,eh,offset,sumpion,...)`:
`datacode` is G or D and `sumpion` remains a Fortran logical. Do not cast it to
an integer in a Fortran caller. Native C backend conversion belongs inside the
wrapper. Backend memory limits and GPU-direct transport requirements still apply.

## Gathering multiple fields

`PSbox::PS_gather(src,grid,mpi_env,dest,nsrc)` gathers onto every rank.
`nsrc` defaults to one. Its two modes have different source strides:

| Mode | Source contract | Per-field elements |
|---|---|---|
| `dest` supplied | Compact read-only local fields; source and destination do not overlap | src: m1*m3*n3p; dest: m1*m3*m2 |
| `dest` omitted | Writable full in-place fields; local data is already at grid%displs | src: m1*m3*m2 |

```fortran
use PSbox, only: PS_gather
call PS_gather(local_fields, kernel%grid, kernel%mpi_env, &
               dest=global_fields, nsrc=2)
```

Allocate `global_fields` with layout `(m1,m3,m2,nsrc)` and the required source
storage before calling. All ranks must agree on global dimensions and `nsrc`.
Empty local slabs participate; globally empty fields and nonpositive `nsrc`
perform no transfer. No caller may reference the first element of empty storage.
Keep source intent unspecified in a helper serving both modes: unconditional
INTENT(INOUT) rejects legitimate read-only sources with a separate destination.

## Kinds and size limits

Use Futile's semantic domains: `f_size_t` for possibly large storage lengths,
byte counts and applicable offsets, and `fmpi_count` for wrapper counts and
MPI datatype-extent displacement vectors. `f_size` returns elements;
`f_sizeof` returns bytes, both as signed `integer(f_size_t)`.

Stored FFT_metadata dimensions/slab indices remain native integers. Widen each
operand before products; converting an already-overflowed native product is too
late. The widened memory estimator is not proof that downstream FFT plans or
GPU allocation element counts support the same large grid. `c_size_t` memory
query values retain their existing unknown-value sentinel and C ABI. Broader
grid/storage-kind migration remains a separate audited change.

## Cavity radii and defaults

These settings matter for implicit-solvent cavities, not vacuum calculations.
Explicit species radii override the tables. An unspecified/unrecognized selector
uses UFF; missing Bondi/Pauling entries also fall back to UFF. If UFF lacks an
element, the existing generic radius is 3 Angstrom. Fallbacks warn on the kernel
communicator root, not once on every MPI rank. They do not establish a physically
calibrated radius for an unknown species.

For soft-sphere cavities, `fact_rigid` defaults to **1.12 UFF, 1.32 Bondi, 1.36
Pauling**, selected through the radius profile. An explicit factor wins. This
changes Bondi/Pauling calculations for tabulated elements too; it is not confined
to fallback elements. Set the factor explicitly to 1.12 to preserve former
universal scaling. One factor applies to the whole cavity, including overrides
and substituted radii. Do not activate radius lookup/defaults in vacuum paths.

## Accelerators and profiling

`setup.accel` can select `KOKKOSCPU` or `KOKKOSGPU` when the adapter is compiled.
Other configured options include CUDA, DBFFT/DBFFTCPU and ONEMATH/ONEMATHCPU;
inspect completed input/schema for the actual build's capabilities.

Kokkos compilation and runtime selection are distinct. One `libpsolverkokkos`
contains selected host/device specializations; CPU selection must remain usable
without initializing a CUDA-default execution space. Do not change backend
while views or FFT plans are alive; finish/finalize the current lifecycle first.
Opaque allocation handles are owners, not raw device addresses. Borrowed views
or rank-zero aliases do not transfer handle ownership.

`KOKKOS_TOOLS_LIBS` and `KOKKOS_TOOLS_ARGS` are forwarded to Kokkos's profiling
settings, without requiring an external profiler for ordinary runs. Dynamic
plugin loading needs a Kokkos build with LIBDL enabled. Tool-dependent profiling
synchronization is separate from ordinary solver execution.

GPU-direct MPI is valid only when the MPI implementation supports the actual
device-pointer payloads. CPU CTest or successful GPU compilation does not prove
GPU-direct transport support on another machine.

## Linking and references

Source the installed `bigdftvars.sh` and use installed pkg-config metadata.
Static PSolver consumers must retain the complete dependency link line, including
the Kokkos adapter when enabled; `-lPSolver-1` alone is insufficient.

Relevant source contracts are in `psolver/src/PSbox.f90`, `PStypes.f90`,
`PSolver_Main.f90`, `createKernel.f90` and `PS_input_variables_definition.yaml`.
Examples/regressions live in `psolver/tests`; `doc/PSBox.rst` documents gather
layouts. `doc/mr432-review.md` records accepted amendments, while
`psolver/kokkos/README.md` records runtime selection and profiling tests.
