# 短毛软绒猫 3D 模型

这是一个短毛软绒猫 3D 模型项目。最终模型保存在 `cat-fur.blend`，并导出为 GLB 文件 `cat-fur.glb`。

预览页使用的模型副本位于 `viewer/cat-fur.glb`。

## 本地预览

在仓库根目录启动静态服务器，托管 `viewer` 目录：

```bash
python3 -m http.server 8766 --directory viewer
```

然后在浏览器打开：

http://127.0.0.1:8766/index.html

该页面会加载 `viewer/cat-fur.glb`（页面内路径为 `./cat-fur.glb`）。

## 文件说明

- `cat-fur.blend`：最终短毛软绒猫 Blender 文件
- `cat-fur.glb`：最终 GLB 导出
- `viewer/`：基于 three.js 的本地预览页
- `cat-fur.png`、`cat-compare.png`：效果图与对比图
- `make_cat.py`、`make_cat_fur.py`、`make_cat_fur_soft.py`、`export_fur_glb.py`：建模与导出脚本
