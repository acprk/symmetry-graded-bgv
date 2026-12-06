cmake_minimum_required(VERSION 3.10)
project(sgbgv_rebuttal_bench CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# Same convention as release/symmetry-graded-bgv/experiments/bench:
#   cmake -Dhelib_DIR=/path/to/helib/share/cmake/helib ..
find_package(helib REQUIRED)

add_executable(bench_m16 bench_m16.cpp)
target_link_libraries(bench_m16 helib)
