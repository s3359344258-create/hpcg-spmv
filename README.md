# HPCG SpMV/SYMGS 优化（计算机组成与体系结构课程项目 · 题目五 SpMV/CSR）

本仓库为课程项目代码仓库：fork 上游 HPCG 3.1，在其上完成 SYMGS 与 SpMV 内核优化，
并附全部构建、测量与复现脚本。文档、实验日志与测量数据见资料仓库
`s3359344258-create/hpcg-spmv-docs`；上游为 `hpcg-benchmark/hpcg`（BSD 3-Clause，见 `COPYING`）。

## 结果（104³，24 线程，交错测量取中位数）

| 配置 | 单次 SYMGS 调用 | 单次 SpMV 调用（MG 内均值） | rating |
|---|---|---|---|
| 上游默认（指针式行存储 + 参考内核） | 30.6 ms | 4.35 ms | 1.775（基线）/ 3.91（同测法 ref） |
| 连续存储 + slab 并行 GS + stencil SpMV | 8.4 ms | 1.82 ms | 4.64 |
| 同上 + 显式 AVX2 stencil（rt=2 三轮交错） | 8.11 ms | 1.58 ms | 5.14 |

SYMGS 单次调用 3.7×、SpMV 2.4×，显式 AVX2 再 +1.09×；整机 rating 约 2.6×（rt=15 口径），
rt=2 三轮交错中位 5.20。HPCG 的 MG 墙钟随重复轮数跳变，故主指标用 `HPCG_MG_TIME` 输出的
内核总时间/调用次数（与轮数无关）；SYMGS 每次 CG 迭代 = 该值 × 8。测法见资料仓 `measurement-protocol.md`。

## 相对上游的改动

| 文件 | 改动 | 原因 |
|---|---|---|
| `src/SparseMatrix.hpp` | 初始化 `optimizationData` 并改为 `mutable`；新增 `spmvData` 字段 | 上游未初始化该字段，惰性建表会解引用野指针；SpMV 与 SYMGS 优化数据需分开存放 |
| `src/ComputeMG.cpp` | V-cycle 改调内核 hook，递归走 `ComputeMG`；MGPROF 增加 SpMV 调用计数 | 上游 `ComputeMG_ref` 直调 `*_ref`，优化在内层不生效 |
| `src/ComputeSYMGS.cpp` | z 向连续分块并行 GS（块内顺序、块间 block-Jacobi），内部平面无分支快路径；快照只拷块边界带 | 参考实现纯串行；波前并行打散访存实测更慢 |
| `src/ComputeSPMV.cpp` | setup 期验证 27 点 stencil 模式；内部行只读 x 邻域 + 活对角值；边界行走连续布局通用路径；AVX2 编译下内层 4 行/iter 显式 SIMD | 参考内核每行 3 次指针表加载 + 324 B 矩阵流量，验证通过后降为每行 8 B；活对角兼容 TestCG 临时放大对角窗口；MSVC 不自动向量化热循环 |
| `scripts/` | 构建、测法、交错 runner、矩阵下载校验、带宽/SpMV 微基准、OpenMP 探针、绘图 | 一键复现 |

被否决方案（8 色着色、两种波前）与验证踩坑记录在资料仓实验日志。

## 构建

需要 Visual Studio 2022（MSVC）与 `/openmp`：

```bat
scripts\build_hpcg.bat base   :: 上游默认配置
scripts\build_hpcg.bat opt    :: 连续存储 + AVX2
```

产物：`build\xhpcg_base.exe`、`build\xhpcg_opt.exe`。

## 运行

```bat
set OMP_NUM_THREADS=24
set HPCG_SYMGS=slab
set HPCG_SLABS=24
build\xhpcg_opt.exe
```

输入文件 `hpcg.dat` 四行：两行注释、`nx ny nz`、运行秒数，例如 `104 104 104` 与 `15`。

| 变量 | 取值 | 说明 |
|---|---|---|
| `HPCG_SYMGS` | `slab` / `ref` | 分块并行 / 参考串行（A/B 用） |
| `HPCG_SLABS` | 整数，默认 24 | 块数，与线程数解耦保证可复现 |
| `HPCG_SPMV` | `stencil_avx` / `stencil` / `contig` / `ref` | 显式 AVX2 stencil（AVX2 编译下默认）/ 标量 stencil / 仅连续布局 / 参考内核 |
| `HPCG_SNAPSHOT` | `bands` / `full` | 只拷块边界带（默认）/ 全向量快照 |
| `HPCG_MG_TIME` | `1` | 退出时打印各内核累计耗时与调用数 |
| `HPCG_SPMV_DEBUG` | `1` | 按网格层打印 SpMV 验证结果与每次调用耗时 |

## 目录

```
src/                 上游源码 + 四处优化
scripts/             构建、测量、复现脚本
README.upstream.md   上游说明（原 README.md）
COPYING              上游 BSD 3-Clause 许可
web/、index.doc 等    上游快照自带文件，未改动
```

## 限制

- 分块预条件子比顺序 GS 略弱（50 → 56 次/轮）。
- 笔记本无法锁频，所有对比用交错 + min/median-of-N。
- 未用硬件性能计数器；带宽为 STREAM 式实测（单通道 DDR5-5600，triad 33.0 GB/s）。
- SpMV 快路径依赖 setup 期模式验证；非 stencil 矩阵自动退回通用路径。

## 已完成项

- [x] 连续存储布局与 SYMGS slab 并行（3.7×）
- [x] 边界带快照（拷贝量 −55…86%）与 slab×规模二维扫描、厚度启发式
- [x] SpMV stencil 模式快路径（2.4×）与显式 AVX2（再 +1.09×）
- [x] 9 矩阵跨稀疏度 roofline、实测带宽天花板闭环
- [x] 行对齐消融（证伪）、线程扩展 per-call 重测（2.77×，8 线程后 plateau）
- [x] 复现脚本固化与数据出处登记
- [x] 上游 fork 与 PR：hpcg-benchmark/hpcg#86（课程提交物，不期望合并）