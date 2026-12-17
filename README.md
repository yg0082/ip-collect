# ip-collect

优选 IP 收集：每 12 小时（北京时间 08:00 / 20:00）从公开清单收集 Cloudflare 优选 IP，
按地区去重后提交回本仓库。只收集优选 IP，不生成订阅。

- `preferred_ips_all.txt`：全部（上限 1000 条）
- `preferred_ips_hk.txt` / `sg` / `jp` / `us` / `tw` / `kr`：按地区（每地区上限 250 条）
- `meta.json`：上次收集时间与各组条数

数据源：`https://raw.githubusercontent.com/yg0082/ip-collect/main/preferred_ips_all.txt` 等。
