# live.m3u

个人 IPTV 订阅列表，由 GitHub Actions 每 6 小时从上游刷新一次，自动去公告、去重、生成标准 UTF-8 M3U。

## 订阅地址

```
https://raw.githubusercontent.com/993562603-hub/iptv-live/main/live.m3u
```

把上面的 raw 链接直接粘贴到 TVBox / DIYP / VLC / 酷9 / TiviMate 等播放器中即可。

如果播放器提示“数量超了”（频道数上限），改用 500 频道的精简版：

```
https://raw.githubusercontent.com/993562603-hub/iptv-live/main/lite.m3u
```

## 手动更新

在仓库 Actions 页面运行 `Update live.m3u` 工作流，或本地执行：

```bash
python update.py
```

`.github/workflows/update.yml` 每 6 小时自动执行，不会因文件更新产生循环触发。
