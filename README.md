# PatonOS-Network-Rules

公共分流规则仓库，给 Stash（家里 / 办公室 Mac）和 FlClash / Mihomo（Find N6）用。一份清单（`sources/catalog.yaml`）生成各客户端要订阅的文件。这里没有节点，也没有一份给所有客户端共用的完整配置。

Public routing rules for Stash (Home / Office Mac) and FlClash / Mihomo (Find N6). One manifest, `sources/catalog.yaml`, generates the files each client subscribes to. There is no node list and no single complete config shared by every client.

v1 的目标是：客户端把现在的远程规则 URL 换成下面的地址之后，分流行为与 2026-12-05 的现状一致。过期的上游名单（尤其是停在 2025-06-06 的那些）原样保留，只打警告，不在这一版里重写。

v1 keeps today's routing behavior when a client swaps its remote rule URLs for the ones below. Upstream lists that are stale — in particular anything still dated 2025-06-06 — are mirrored as-is and flagged. They are not rewritten in this version.

**`main` 合并之前，下面的 raw 地址还不会生效。** 不要提前把正在使用的客户端指到这个仓库。

**The raw URLs below do not serve this snapshot until it is merged to `main`.** Do not point a live client at the repository before that.

## 无节点、无凭据 / No nodes, no credentials

本仓库只发布规则与转换脚本。不要提交，也不要期待这里出现：

This repository publishes rules and converters only. Do not commit, and do not expect to find:

- 节点地址、节点名、UUID、密码、密钥、订阅令牌
- MitM 证书、Stash Override、Tailscale 节点
- 私有 DNS 解析器地址，或一份完整的私人客户端配置

示例里的策略组只用 `DIRECT` 和 `REJECT` 占位。真实节点留在私人配置里。

Example proxy groups use `DIRECT` and `REJECT` as placeholders. Real nodes stay in the private config.

## 如何订阅 / How to subscribe

基础地址：

```text
https://raw.githubusercontent.com/Paton-Liu/PatonOS-Network-Rules/main/
```

有两种接法。两种展开之后，策略和顺序都对照过 2026-11-22 的 Stash 规则摘录。

Two ways to wire a client. Expanded, both match the 2026-11-22 Stash rule excerpt in policy and order.

### 方案 A：只替换现在的远程 URL

`rules:` 保持今天的写法（个人规则仍写在配置里）。对照文件：

- Stash：`examples/inline-stash.rules.txt`（46 条，与摘录一致）
- FlClash：`examples/inline-flclash.rules.txt`（40 条：没有 Cursor / Grok Bot，也没有 ByteDance）

每个 `rule-providers` 只改 `url`，保留原来的 `type`、`behavior`、`format`、`path`、`interval`。例如 OpenAI：

```yaml
openai:
  type: http
  behavior: classical
  format: yaml
  url: https://raw.githubusercontent.com/Paton-Liu/PatonOS-Network-Rules/main/dist/rules/openai.yaml
  path: ./rule-providers/openai.yaml
  interval: 172800
```

Apple 今天是 Surge 文本，所以继续用 `format: text`，地址换成 `dist/rules/apple.list`。不要整文件覆盖私人配置。

Apple stays `format: text`. Point it at `dist/rules/apple.list`. Do not replace a private config with a file from this repo.

### 方案 B：个人规则也改为订阅

示例（含 `rule-providers`、规则顺序、占位策略组）：

- Stash：`examples/stash.snippet.yaml`
- FlClash：`examples/flclash.snippet.yaml`

个人规则按「同策略、且在原列表里相邻」切成独立文件，这样 `RULE-SET` 的位置和 `no-resolve` 与摘录一致。`lan_no_resolve` 和 `china_ips` 在规则行上带 `no-resolve`，文件内部不写这个标志。

Personal rules are split into adjacent, single-policy sets so each `RULE-SET` keeps the excerpt's position. `no-resolve` stays on the `lan_no_resolve` and `china_ips` rule lines, not inside the files.

Stash 5 的 `rule-providers` 都写了 `path`。本仓库的地址不需要鉴权头。策略组名不使用括号。示例不使用 Mihomo 的 YAML 锚点，也不把 classical 名单编成 MRS。

Stash 5 providers include `path`. These URLs need no auth headers. Policy names have no parentheses. Examples do not use Mihomo YAML anchors, and classical sets are not compiled to MRS.

`dns.fake-ip-filter` 只发布 Cursor 的五个后缀，见 `dist/rules/personal/fake-ip-filter.txt`。把它合并进私人 `dns` 段。解析器地址不在这里。

`dns.fake-ip-filter` publishes five Cursor suffixes in `dist/rules/personal/fake-ip-filter.txt`. Merge those into the private `dns` block. Resolver addresses are not published.

## 目录 / Layout

| 路径 | 作用 |
| --- | --- |
| `sources/catalog.yaml` | 唯一清单：上游 URL、个人规则、规则顺序、策略组名 |
| `sources/fixtures/stash-rules-20261122.txt` | 2026-11-22 摘录，用来核对行为，不是订阅文件 |
| `dist/rules/` | 上游名单的原样快照，以及 Apple 的 Clash 文本 / YAML |
| `dist/rules/personal/` | 个人规则层。刷新上游时不会写进上游文件 |
| `dist/rules/mrs/personal/` | 仅个人 domain / ipcidr 的 Mihomo MRS，示例不引用 |
| `examples/` | 各客户端片段，以及与今天一致的内联规则 |
| `metadata/sources.json` | 上游 URL、更新日期、许可证、哈希、是否过期 |
| `metadata/INVENTORY.md` | 上表的可读版本 |
| `scripts/refresh.py` | 拉取、转换、生成、核对 |
| `.github/workflows/refresh.yml` | 推送、PR、定时刷新 |

17 个上游 provider 今天都是 `behavior: classical`，所以发布格式保持 classical YAML（Apple 是 classical 文本）。纯域名的个人规则用 domain（`+.example.com` 表示 DOMAIN-SUFFIX），纯 IP 用 ipcidr。含 `DOMAIN-KEYWORD` 的个人规则仍是 classical。MRS 只加在 domain / ipcidr 个人规则旁边，不是唯一产物，也不覆盖那 17 个 classical 名单。

All 17 upstream providers are classical today, so they stay classical YAML (Apple stays classical text). Personal domain-only sets use domain behavior (`+.example.com` stands for `DOMAIN-SUFFIX`). Personal IP sets use ipcidr. Keyword sets stay classical. MRS is an extra file beside domain/ipcidr personal sets only.

## Stash 与 FlClash 的差异 / Client differences

两边共用同一份可移植规则；示例按各自今天的用法指向不同文件。

The portable rule files are shared. Each example points at the file that client uses today.

| 规则 | Stash | FlClash / Find N6 |
| --- | --- | --- |
| Netflix | `dist/rules/netflix_classical.yaml`（1157 条） | `dist/rules/netflix.yaml`（38 条） |
| 中国域名 | `dist/rules/china_classical.yaml`（3721 条） | `dist/rules/china.yaml`（30 条） |
| 全球 | `dist/rules/global_classical.yaml`（35278 条） | `dist/rules/global.yaml`（156 条） |
| ByteDance | 有，策略 DIRECT | 今天没有 |
| Cursor → Grok Bot | 有 | 今天没有 |

`Netflix.yaml`、`China.yaml`、`Global.yaml` 的文件头 `TOTAL` 大于正文条数。这是上游文件本身的样子，v1 不改。

Those three shorter files report a header `TOTAL` larger than the payload. That is how upstream publishes them. v1 leaves them unchanged.

## 上游与过期 / Upstream and staleness

默认上游是 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)。Apple 来自 [ConnersHua/RuleGo](https://github.com/ConnersHua/RuleGo) 的 Surge 列表；仓库里同时有这份列表的原样副本，以及 Clash classical 的 `apple.yaml` / `apple.txt`（规则行相同，没有策略名）。

The default upstream is blackmatrix7/ios_rule_script. Apple comes from the ConnersHua/RuleGo Surge list. The repo keeps that byte copy and also publishes Clash classical `apple.yaml` and `apple.txt` with the same rule lines and no policy names.

快照日是 `2026-12-05`。早于 `2026-06-08`（180 天）的名单记为 stale，仍然发布。当前 stale 的包括停在 2025-06-06 的 OpenAI、BardAI、Claude、YouTube、Spotify、Netflix、Hulu、HBO、WeChat，以及 Telegram（2025-09-10）、Disney（2025-07-30）、Google（2026-05-12）、Apple（上游提交 2023-11-11，列表本身没有 UPDATED）。完整表在 `metadata/INVENTORY.md`。

The snapshot date is `2026-12-05`. A list older than `2026-06-08` (180 days) is stale and is still published. That includes the 2025-06-06 OpenAI, BardAI, Claude, YouTube, Spotify, Netflix, Hulu, HBO, and WeChat lists, plus Telegram (2025-09-10), Disney (2025-07-30), Google (2026-05-12), and Apple (upstream commit 2023-11-11; the list has no UPDATED header). The full table is `metadata/INVENTORY.md`.

## Actions / 刷新

`.github/workflows/refresh.yml` 不使用仓库密钥，只拉取公开的 GitHub raw 文件。

The workflow uses no repository secrets. It only fetches public GitHub raw files.

- **pull request 和 push 到 `main`：** 用已提交的快照重新生成派生产物并比对。上游字节如果变了，只打警告，不改这次提交，检查仍然成功。过期名单也是警告，不会让检查失败。
- **每天 00:17（北京时间）以及手动运行：** 重新下载上游，写回快照，有变化就提交。过期名单照样发布。

本地：

```bash
python3 -m pip install -r requirements.txt
bash scripts/install_mihomo.sh   # 仅用于 domain/ipcidr 的 MRS，版本钉在 v1.19.34
python3 scripts/refresh.py update
python3 scripts/refresh.py check
```

改规则时编辑 `sources/catalog.yaml`，再运行 `update`。不要手改 `dist/`、`examples/`、`metadata/` 或 `SOURCES.md`。

Edit `sources/catalog.yaml`, then run `update`. Do not hand-edit `dist/`, `examples/`, `metadata/`, or `SOURCES.md`.

## 许可证 / License

`LICENSE` 是 GPL-2.0，与 blackmatrix7/ios_rule_script 仓库的许可证一致。上游名单是原样副本，文件头里的作者和更新日期保留着。来源、Apple 列表没有 LICENSE 文件这件事，以及上游 README 里的特别声明，写在 `SOURCES.md`。

`LICENSE` is GPL-2.0, matching the license GitHub reports for blackmatrix7/ios_rule_script. Upstream snapshots are byte copies and keep their author and updated headers. Attribution, the missing RuleGo license, and the upstream README's extra disclaimer are in `SOURCES.md`.

## 切换前需要确认 / Confirm before pointing a client here

1. 等这个变更进入 `main` 之后，raw 地址才会更新。
2. Find N6 是否继续使用较短的 Netflix / China / Global 文件，而不是 Stash 的 classical 全量文件。
3. Find N6 今天没有 Cursor → Grok Bot，也没有 ByteDance。文件已经发布，但 FlClash 示例默认不引用它们。
4. `fake-ip-filter` 使用 `+.域名`。请对照私人配置里的写法；解析器 IP 没有、也不应该从这里恢复。
5. 个人规则若改成订阅（方案 B），确认各客户端仍有这些策略组：Grok Bot、F1 TV、全球加速、Speedtest、苹果服务、黑白名单，以及 OpenAI、Google、Telegram、Netflix 等。
6. 2025-06-06 和其他 stale 名单在 v1 保持原样。若要换新名单，那是后续版本的决定。
7. blackmatrix7 的 README 另有特别声明；RuleGo 的 Apple 列表没有 LICENSE 文件。是否长期公开镜像，由仓库所有者决定。
8. 上游 classical 文件里的 `PROCESS-NAME` 和 `IP-ASN` 原样保留。安卓上的 FlClash 可能匹配不到进程名，这与今天使用同一份上游文件时一样。
9. `GEOIP,CN,DIRECT` 仍是内联规则，依赖客户端自己的 GeoIP 数据库。
10. 定时刷新会用 Actions 自带的权限把新快照提交回 `main`，不需要另外配置密钥。
