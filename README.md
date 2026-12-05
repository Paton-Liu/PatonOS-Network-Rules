# PatonOS-Network-Rules

Stash（Mac）和 FlClash / Mihomo（Find N6）共用的一份 Clash 分流规则。两边订阅同一组 URL。没有节点，也没有第二份完整客户端配置。

One shared Clash ruleset for Stash (Mac) and FlClash / Mihomo (Find N6). Both clients subscribe to the same URLs. There are no nodes and no second full client config.

个人规则仍是独立一层，从 `sources/catalog.yaml` 生成，不会写进上游快照。可选的 Mihomo MRS 只覆盖个人 domain / ipcidr，共享示例不引用它。

Personal rules stay in their own layer, generated from `sources/catalog.yaml`, and are not mixed into upstream snapshots. Optional Mihomo MRS covers personal domain/ipcidr sets only. The shared example does not use it.

**合并到 `main` 之前，下面的 raw 地址还不会更新。不要提前改正在使用的客户端。**

**These raw URLs do not update until this snapshot is on `main`. Do not point a live client here before that.**

```text
https://raw.githubusercontent.com/Paton-Liu/PatonOS-Network-Rules/main/
```

## 无节点、无凭据 / No nodes, no credentials

不要提交，也不要期待这里出现：节点地址、单个节点名、UUID、密码、密钥、订阅令牌、MitM 证书、Stash Override、Tailscale 节点、私有 DNS 解析器、`proxy-providers`，或一份完整私人配置。

Do not commit node addresses, individual node names, UUIDs, passwords, keys, subscription tokens, MitM certificates, Stash Override files, Tailscale node details, private DNS resolvers, a `proxy-providers` block, or a full private config.

策略组只引用名为 `自建 VPS 节点` 的远程代理 provider，不写它的订阅地址或令牌。`节点选择` 和 `最低延迟` 只用这个 provider，不列 `DIRECT`、`REJECT` 或单个节点。其余 select 组的 `proxies` 是 `DIRECT`、`节点选择`、`最低延迟`（`DIRECT` 在前），并 `use` 这个 provider，这样可以选其中的单个节点。`PT Sites` 的预期默认仍是 `DIRECT`，不包含 `REJECT`。`黑白名单` 在这三项后面加 `REJECT`。规则指向的策略组名需要客户端自己已经有，包括 `Grok Bot`、`PlayStation` 和 `PT Sites`。ByteDance 走 `DIRECT`，不新增策略组。

Proxy groups reference a remote proxy provider named `自建 VPS 节点` and do not include its subscription URL or token. `节点选择` and `最低延迟` use that provider only, with no `DIRECT`, `REJECT`, or individual nodes. Every other select group lists `DIRECT`, `节点选择`, and `最低延迟` in `proxies` (`DIRECT` first) and also uses the provider, so one of its nodes can be chosen. The intended default for `PT Sites` is still `DIRECT`, and that group does not include `REJECT`. `黑白名单` adds `REJECT` after those three. The client still needs every policy name the rules use, including `Grok Bot`, `PlayStation`, and `PT Sites`. ByteDance stays `DIRECT`.

## 如何订阅 / How to subscribe

共享片段：`examples/Paton-VPN.yaml`。

Stash 用远程文件名给导入的配置命名，并且通常只保留第一个点之前的部分。因此用下面第一条 raw URL 导入后，配置名是 `Paton-VPN`。`examples/clash.snippet.yaml` 仍由 `scripts/refresh.py` 写成一份完全相同的副本，旧 raw URL 继续可用；从旧 URL 导入时，配置名仍是 `clash`。

Shared snippet: `examples/Paton-VPN.yaml`.

Stash names an imported profile from the remote filename and keeps the part before the first dot, so importing the first raw URL below names the profile `Paton-VPN`. `examples/clash.snippet.yaml` is still written by `scripts/refresh.py` as the same bytes, so the previous raw URL keeps working. An import of that older URL is still named `clash`.

```text
https://raw.githubusercontent.com/Paton-Liu/PatonOS-Network-Rules/main/examples/Paton-VPN.yaml
https://raw.githubusercontent.com/Paton-Liu/PatonOS-Network-Rules/main/examples/clash.snippet.yaml
```

与摘录一致的内联规则（展开后的 42 条）：`examples/inline-rules.txt`。

The same expanded rules, 42 lines: `examples/inline-rules.txt`.

每个 rule-provider 都是完整名单。Netflix、China、Global 没有短文件。Apple 用 Clash classical YAML（`dist/rules/apple.yaml`）；`apple.txt` 是同一份规则的文本形式。名为 `自建 VPS 节点` 的代理 provider 不在这个仓库里；把它当作 Stash 基础配置导入时，私人 Override 里要有这个同名 provider。

Every rule-provider is the full list. There is no short Netflix, China, or Global file. Apple is Clash classical YAML, with the same rules repeated as text. The proxy provider named `自建 VPS 节点` is not in this repository. A Stash base profile imported from this snippet still needs that provider, with this exact name, in the private override.

复制 `rule-providers` 和 `rules`，或只替换远程 URL。不要用这个片段覆盖私人配置。`path`、`type: http`、`interval: 172800` 都写了。不需要鉴权头。策略组名没有括号。

Copy `rule-providers` and `rules`, or replace only the remote URLs. Do not overwrite a private config with this snippet. Providers include `path`, `type: http`, and `interval: 172800`. No auth header. Group names have no parentheses.

例如：

```yaml
openai:
  type: http
  behavior: classical
  format: yaml
  url: https://raw.githubusercontent.com/Paton-Liu/PatonOS-Network-Rules/main/dist/rules/openai.yaml
  path: ./rule-providers/openai.yaml
  interval: 172800
```

`dns.fake-ip-filter` 是可选的 Stash DNS 附加片段，不是第二份配置。域名在 `dist/rules/personal/fake-ip-filter.txt`，只有 Cursor 的五个后缀。

`dns.fake-ip-filter` is an optional Stash DNS add-on, not a second config. The five Cursor suffixes are in `dist/rules/personal/fake-ip-filter.txt`.

Find N6 上如果还有只给自己用的 `代理` 组，留在私人配置里。共享片段不定义它，因为规则不引用它。

## 目录 / Layout

| 路径 | 作用 |
| --- | --- |
| `sources/catalog.yaml` | 唯一清单：上游、个人规则、共享规则顺序、策略组名和成员 |
| `sources/fixtures/shared-rules.txt` | 共享规则展开后的 42 条，用来核对 |
| `dist/rules/*.yaml` | 订阅用的完整 classical YAML |
| `dist/rules/*.txt` | 被替换名单的完整 classical 文本，不是短名单 |
| `dist/rules/personal/` | 个人规则层 |
| `dist/rules/mrs/personal/` | 可选 MRS，仅个人 domain / ipcidr |
| `examples/Paton-VPN.yaml` | 唯一的共享示例。Stash 导入后的配置名是 Paton-VPN |
| `examples/clash.snippet.yaml` | 与上一份字节相同的生成副本，旧 raw URL 继续可用 |
| `metadata/INVENTORY.md` | 每个文件的来源、日期、是否过期 |
| `SOURCES.md` | 许可证和出处 |
| `scripts/refresh.py` | 拉取、转换、生成、核对 |

规则顺序（Clash 自上而下）：个人 `.local`、局域网、`lan_no_resolve`、TeslaMate 都走 DIRECT；`pt_hdsky` 和 `pt_other` 走 PT Sites；Grok Bot，然后 OpenAI / Bard / Claude 走 OpenAI；F1 TV（`formula1.com`、`f1.com`、`f1tv.com`）；Speedtest；Telegram；Apple Services；YouTube，然后 Netflix、Disney+、Spotify、PlayStation，再然后 Google（YouTube 在 Google 之前）；ByteDance → DIRECT；微信 → DIRECT（在中国名单之前）；中国名单和中国 IP → DIRECT；`GEOIP,CN,DIRECT`；`global` → 全球加速；最后 `MATCH,黑白名单`。Dia/Arc（`global_browser`）和 TMDB（`global_themoviedb`）已从个人层删除，这些域名落到后面的兜底，通常是 `global` → 全球加速，否则是 `MATCH` → 黑白名单。`全球加速` 策略组保留，`global` 仍使用它。PlayStation 用 v2fly 的 `playstation` 分类，不包含更宽的 `sony` 分类，并且排在中国名单和全球加速之前，所以这些域名走 PlayStation，而不是全球加速或中国直连。`PT Sites` 的预期默认是 `DIRECT`。没有单独的 Hulu 或 HBO 规则。Hulu 域名留在 Disney 名单里，因此走到 Disney+。HBO / Max 域名已经在 Global 名单里，因此走到全球加速，而不是黑白名单。

## 哪些名单换了源 / What changed upstream

仍用 blackmatrix7 完整 classical 文件、且 2026-12-05 快照里未过期的：`china.yaml`（3721）、`china_ips.yaml`（19619）、`global.yaml`（35278）、`bytedance.yaml`（372）。短的 China / Global 文件已删除。

这些名单不再使用 2025-06-06 或 RuleGo 2023-11-11 的旧文件。出处、许可证和日期在 `SOURCES.md` 与 `metadata/INVENTORY.md`。

| 规则 | 现在的来源 | 约略条数 | 旧名单约略条数 |
| --- | --- | --- | --- |
| OpenAI | OpenAI Help Center 官方允许域名，去掉第三方 | 7 | 35 |
| Bard / Gemini | v2fly `google-gemini`（MIT，内容更新 2026-11-23） | 50 | 10 |
| Claude | Claude Code 官方网络页里的 Anthropic 域名，加上 v2fly `anthropic`（MIT，2026-11-07） | 30 | 3 |
| Google | v2fly `google`（MIT，2026-12-03），不含 YouTube | 948 | 701 |
| Telegram | v2fly `telegram` 域名（2026-06-02）加 Telegram 官方 `cidr.txt` | 35 | 46 |
| Apple | Apple Support 101555（页面发布日 2026-08-07），去掉共享证书、中继和 CDN 主机 | 129 | 20 |
| Spotify | v2fly `spotify`（2026-10-26），去掉第三方实验主机，保留专用 CDN | 27 | 30 |
| YouTube | v2fly `youtube` 域名（MIT，分类提交仍是 2026-02-10）加上 ipverse 上 YouTube AS43515 / AS36040 的聚合前缀（CC0，文件提交 2026-12-01 和 2026-12-02） | 域名加 IP，见清单 | 183。没有找到更新的兼容域名名单 |
| Netflix | v2fly `netflix` 域名（MIT，2026-10-26）加上 ipverse 上 Netflix AS2906 / AS40027 / AS55095 的聚合前缀（CC0，按日更新） | 域名加 IP，见清单 | 1157（其中大部分是 IP）；中间曾短暂只剩 28 条域名 |
| Disney+ | v2fly `disney`（2026-10-26），包含 `data/hulu`，去掉第三方统计和同意主机，保留专用 CDN | 见清单 | 174。Hulu 不再单独发布 |
| PlayStation | v2fly `playstation`（MIT，2026-10-15）。只有 `playstation`、`playstation.com`、`playstation.net`、`playstationnetwork.com`、`sonyentertainmentnetwork.com` | 5 | 个人短名单只有 `playstation.com`，策略是全球加速。不使用 v2fly `sony` |
| Hulu / HBO | 不单独发布 | — | Hulu 留在 Disney 名单里；HBO / Max 留在 Global 名单里 |
| WeChat | v2fly `tencent` 全量（2026-12-04），没有单独的 wechat 文件 | 706 | 31 |

Telegram 仍用 v2fly 域名（2026-06-02）和官方 `cidr.txt`（Last-Modified 仍是 2021-10-01），刷新时会警告。没有找到更新且许可证兼容的完整替代。Hulu 和 HBO 不再作为独立名单发布。YouTube 的域名分类没有更新的替代；IP 前缀来自 2026-12 的 ipverse 文件。

GPL-3.0 的 Loyalsoldier / MetaCubeX 和 AGPL-3.0 的 SukkaW 没有采用，避免和本仓库的 GPL-2.0 冲突。v2fly 是 MIT，通知保留在文件头里。

## Actions

`.github/workflows/refresh.yml` 不使用仓库密钥。

- pull request 和 push 到 `main`：用已提交的快照重新生成示例、文本和 MRS，不一致就失败。上游内容如果变了，只警告，不改这次提交。过期日期是警告。
- 每天 00:17（北京时间）和手动运行：重新下载并转换。规则正文没变就不会为了时间戳再提交。

```bash
python3 -m pip install -r requirements.txt
bash scripts/install_mihomo.sh
python3 scripts/refresh.py update
python3 scripts/refresh.py check
```

改 `sources/catalog.yaml` 后再运行 `update`。不要手改 `dist/`、`examples/`、`metadata/` 或 `SOURCES.md`。

## 许可证 / License

`LICENSE` 是 GPL-2.0。blackmatrix7 的快照仍是 GPL-2.0 原文。v2fly 转换结果保持 MIT 声明。官方页面没有软件许可证，这里的整理结果按 GPL-2.0 发布，并在 `SOURCES.md` 写明出处。

## 切换前需要确认 / Confirm before use

1. 先合并到 `main`，raw 地址才会更新。
2. 客户端要有这些策略组：`节点选择`、`最低延迟`、`Grok Bot`、`F1 TV`、`PlayStation`、`PT Sites`、`全球加速`、`Speedtest`、`Apple Services`、`黑白名单`，以及 OpenAI、Google、Telegram、Spotify、YouTube、Netflix、Disney+。这些组引用名为 `自建 VPS 节点` 的 provider；订阅地址和令牌只在私人 Override 里。`PT Sites` 的预期默认是 `DIRECT`，成员是 `DIRECT`、`节点选择`、`最低延迟`，再加上该 provider，不含 `REJECT`。不需要名为 Hulu 或 HBO 的组。Bard 和 Claude 仍指向名为 OpenAI 的组。
3. OpenAI / Claude 的官方页面还列了支付、客服、错误上报、代码托管等第三方域名。那些没有放进规则，避免无关流量被分到对应策略组。Apple、Spotify、Disney+ 同样去掉高误伤的第三方主机，写在 `sources/catalog.yaml` 的 `omit_rules` 里，刷新不会把它们加回来。Spotify 与 Disney+ 的专用 CDN 主机仍留在对应组。The same exclusion covers Apple, Spotify, and Disney+: high-collateral third-party hosts stay in `omit_rules`, and dedicated streaming CDN hostnames stay in the Spotify and Disney+ groups.
4. Netflix 的 IP 是 Netflix 自己宣告的 AS2906、AS40027、AS55095 聚合前缀，不是 2025-06-06 那份含运营商机房小段的旧名单。正则已改成 `DOMAIN-KEYWORD`。
5. WeChat 文件实际是 v2fly 的整个 Tencent 分类（含 QQ、微信支付、腾讯云等），策略仍是 DIRECT。
6. Apple 使用支持文档里的主机和 `17.0.0.0/8` 等地址段，不是旧的 `apple.com` 大后缀。已从苹果名单去掉的共享主机：`vertexsmb.com`、`crl3.digicert.com`、`crl4.digicert.com`、`ocsp.digicert.com`、`ocsp.digicert.cn`、`apple-relay.cloudflare.com`、`cp4.cloudflare.com`、`apple-relay.fastly-edge.com`、`appldnld.apple.com.edgesuite.net`。`appldnld.apple.com` 和 `apple-relay.apple.com` 仍在。Apple keeps the support-document hosts and those IP ranges. The shared certificate, relay, and CDN names above are omitted; the two Apple-owned hosts stay.
7. YouTube 域名分类的最后提交仍是 2026-02-10。Telegram 域名是 2026-06-02；官方 IP 列表的 Last-Modified 是 2021-10-01，2026-12-05 拉取时内容仍是这一份。
8. `GEOIP,CN` 仍是内联规则，依赖客户端自己的 GeoIP 数据。`PROCESS-NAME` 和 `DOMAIN-REGEX` 不在共享规则里。Google 视频节点名里的 `sn-2x3`、`sn-ni5`、`sn-j5o` 用 `DOMAIN-KEYWORD` 表示。Disney 的 `hses` / `hses1`–`hses7.akamaized.net` 写成精确 `DOMAIN`。Spotify 去掉 `cdn-spotify-experiments.conductrics.com`，仍保留 `audio-ak-spotify-com.akamaized.net`、`spotify.map.fastly.net`、`spotify.map.fastlylb.net` 和 `spotify.com.edgesuite.net`。Disney+ 去掉 `disney.my.sentry.io`、`disney-portal.my.onetrust.com`、`espn.hb.omtrdc.net`、`espndotcom.tt.omtrdc.net` 和 `disneyplus.com.ssl.sc.omtrdc.net`，仍保留 `hsprepack.akamaized.net` 和 `disneyplus.bn5x.net`。
9. PlayStation 是 v2fly `data/playstation`，会自动刷新。名单是裸后缀 `playstation`，加上 `playstation.com`、`playstation.net`、`playstationnetwork.com`、`sonyentertainmentnetwork.com`。不包含 v2fly `sony`（Sony Pictures、ISP、各地区 `sony.com`）。原先的个人名单 `global_playstation` 不再发布。这条规则在中国名单和全球加速之前，因此 PlayStation 流量走 PlayStation 组。
10. F1 TV 个人名单在 `formula1.com` 和 `f1.com` 之外增加 `f1tv.com`。不加非第一方域名。`hdsky`、`hddolby`、`chdbits` 仍是原来的两条个人 RULE-SET，策略改为 `PT Sites`。
