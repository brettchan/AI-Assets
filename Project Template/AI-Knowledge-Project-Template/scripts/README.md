# KB Maintenance Scripts

## Wiki sensors

執行完整檢查：

```bash
python3 scripts/wiki_sensors.py
python3 scripts/wiki_sensors.py --json
```

只讓新問題造成失敗：

```bash
python3 scripts/wiki_sensors.py --regression-only
```

`wiki_sensor_baseline.json` 只能保存已人工檢視並接受的既有 finding。新專案預設使用空 baseline，不應用 baseline 隱藏尚未審查的問題。

## Entity watchlist

`entity_watchlist.txt` 用來監控反覆被實質討論、但尚未建立 entity page 的具名工具、系統、協定或產品。

新領域開始時先保持空白。只有在具名對象確實成為穩定知識節點時才加入。
