# PGV · DBX

離線啟動前請確認本機已備妥所選架構的映像檔。PGV 可重建暫存執行目錄。資料目錄由 VOS 預先建立，升級請沿用原儲存空間。若出現 PGV storage not ready，請先還原原始掛載並檢查 PostgreSQL 資料、Redis AOF 和目錄權限，再重新啟用應用程式。請勿建立空目錄或刪除遷移紀錄。升級會短暫中斷資料庫連線，API、連接埠及驗證方式不變。

從 VOS 應用程式抽屜開啟 PGV。直連沿用原有入口，透過帶裝置路徑前綴的遠端網址存取時，應用程式資源與登入請求會保留前綴。 如果舊版遠端入口顯示「使用 VOS 登入」，請按下按鈕並在 VOS 授權視窗確認，再返回應用程式。

升級時沿用原應用程式儲存空間，併為舊 `amd` 和 `arm` 分別選擇 `amd-cpu` 和 `arm-cpu`。透過 VOS API 升級時顯式傳入新 `profiles`。回退時選擇舊版本對應選項。應用 API 保持一致。

VOS 的 PGV 分組下只有兩個並列子頁面：**資料庫連接器**和**接入指南**。指南包含接入、建庫、初始賬戶、配置參考和完整遷移維護文件。

該應用統一提供 PostgreSQL 17、共享 Redis 和 DBX 資料管理介面。
PostgreSQL 預設使用 400 個連線和 2048 MB 共享緩衝，可在安裝設定中的
`POSTGRES_MAX_CONNECTIONS`、`POSTGRES_SHARED_BUFFERS_MB` 調整。修改或升級引數會重啟 PGV，
依賴它的應用會短暫斷開資料庫連線。若原先手動配置了更高容量，請在這兩個配置項中保留原值。
在 VOS 側邊欄開啟 PGV，使用 VOS 管理員登入後，PostgreSQL 與 Redis 會自動連線，
無需手動輸入資料庫憑據。啟動時不顯示社群推廣彈窗，直接進入資料庫工作區。
支援 SQL 查詢、表資料瀏覽和 Redis 鍵值檢視。

原 PGV 的應用 ID、PostgreSQL 地址、宿主機連接埠、業務資料庫、使用者和資料目錄保持相容。
應用在 `vos_default` Docker 網路中為 WeKnora、Immich、Nowen Video 預置獨立資料庫、使用者和擴充功能。

從舊 PGV（包括 0.0.33）更新時，安裝器按實際 PostgreSQL 版本和擴充功能自動遷移
PG16 資料，成功恢復、初始化後才切換到 PG17，並保留原 PG16 目錄和備份。
遷移映象同時包含 PG16/PG17 PostGIS；普通使用者無需終端操作。
失敗時原資料仍為 PG16；零位元組檔案及 `.partial` 檔案不屬於有效備份。
管理員故障恢復可使用安裝包內的 `recover-pg16.sh`；該指令碼先做獨立離線備份，
再呼叫同一自動遷移流程。

PGV 在首次開啟及 VOS 切換語言時同步介面語言。開啟 VOS 頂欄的語言選單，可選擇簡體中文、繁體中文、English、日本語、한국어、Русский 或 Français。PGV 獨立執行時可在應用的外觀設定中選擇語言。資料庫協議和 API 契約保持原樣。
頂部淺藍色“生產”標記提醒當前連線為共享業務資料庫，並非錯誤。
左上角與 VOS 應用列表統一使用藍青色 V 形立方體 PGV 圖示。

繁體中文介面採用臺灣用語，適用於資料庫連線、資料表、匯入與匯出及搜尋管理。

## 網路地址

其他同在 `vos_default` 網路內的容器使用：

```text
pgv:5432
```

為相容舊應用，`shared-pgv:5432` 仍會保留。不要使用裸 `postgres:5432`，
避免解析到 VOS 平臺或其他應用的 Postgres。

應用預設將 Postgres 暴露到宿主機 `25432` 埠。`vos_default` 網路內的
容器仍建議使用 `pgv:5432`；宿主機連接埠主要用於除錯或 Docker
網路外客戶端接入。

## 資料瀏覽器

應用自帶 DBX 資料瀏覽器，用於檢視資料庫、表和行資料。安裝後會透過 `routers.yml`
在 VOS 側邊欄註冊獨立的 `PGV` 頂級頁面。
資料瀏覽器按安裝 profile 拉取飛書發布表記錄的華為雲 `pgv-viewer` 映象。
安裝包的 `manifest.yml` 也保留 `frontend.enabled: true` 和 `frontend.basePath: /app/com.ictrek.pgv`，
用於相容當前仍從應用列表讀取 `frontend_enabled/frontend_base_path` 的 VOS“我的應用”開啟按鈕。
頁面由 VOS HTTPS 閘道器代理到：

```text
https://<vos-host>:1180/app/com.ictrek.pgv/
```

如果透過外部埠對映訪問 VOS 閘道器，也必須使用該閘道器埠對應的 HTTPS 地址。
直接使用 `http://<vos-host>:1180/app/com.ictrek.pgv/` 會返回平臺 404。

宿主機除錯埠（頁面登入仍需由 VOS 側邊欄注入登入橋接）：

```text
http://<vos-host>:25433/app/com.ictrek.pgv/
```

DBX 自動開啟以下 PostgreSQL 連線，以及共享 Redis 的 DB 0：

```text
postgres://postgres:<VOS_POSTGRES_PASSWORD>@pgv:5432/postgres
```

可透過 `PGV_VIEWER_PORT` 修改訪問埠，透過 `PGV_VIEWER_DB_NAME` 修改預設開啟的資料庫。
PGV 超級使用者密碼複用當前 VOS 主機注入的 `VOS_POSTGRES_PASSWORD`，安裝時無需單獨設定；資料瀏覽器使用同一密碼連線。業務應用應使用各自的普通資料庫使用者。

## 共享 Redis

PGV 同時提供獨立 Redis，供 HybRAG 和其他 VOS 應用顯式接入：

```text
REDIS_ADDR=pgv-redis:6379
REDIS_PASSWORD=<当前 VOS 注入的 VOS_REDIS_PASSWORD>
REDIS_DB=<为应用分配的 0–15 数据库编号>
REDIS_PREFIX=<应用专属前缀，例如 hybrag:>
```

僅在 `vos_default` 網路內提供服務，不對映宿主機連接埠；網路別名為
`pgv-redis` / `ictrek-pgv-redis`，不註冊 `redis` 或 `hybrag-redis`。
密碼複用 VOS 注入的 `VOS_REDIS_PASSWORD`，缺失時拒絕啟動，不使用無密碼回退。
資料存放在 `${VOS_APP_STORAGE_PATH}/redis`，開啟 AOF（每秒同步），使用
`noeviction`，避免快取淘汰靜默刪除任務佇列或流記錄。
不同應用應使用不同 DB 編號和鍵字首；這些僅用於命名隔離，不是訪問控制。

複用 HybRAG 已使用的華為雲基礎映象：AMD 為 `ictrek/redis:7.0-alpine`，
ARM 為 `ictrek-arm/redis:7.0-alpine`，打包指令碼寫入對應 `REDIS_*_IMAGE`。
現有 HybRAG 安裝仍固定連線自己的 `hybrag-redis`；切換時需在 HybRAG 側修改
`REDIS_ADDR` 並處理舊佇列/會話資料，確認共享例項健康後再停用舊 Redis。
本改動不自動遷移或切換已有應用。

## WeKnora 配置

```text
DB_HOST=ictrek-pgv
DB_PORT=5432
DB_USER=weknora
DB_PASSWORD=weknora
DB_NAME=WeKnora
RETRIEVE_DRIVER=postgres
```

初始化會在 WeKnora 資料庫中執行 `CREATE EXTENSION vector;`，並建立
`pg_trgm`。如果映象提供 `pg_search`，也會建立該擴充功能。

PGV 會使用 Postgres 超級使用者維護 WeKnora 資料庫許可權：資料庫 owner、`public`
schema、已有表/序列/函式和預設物件許可權都會授給 `WEKNORA_DB_USER`。`pg_search`
擴充功能的建立和升級也由 PGV 側執行；WeKnora/HybRAG 普通執行使用者只負責業務表遷移，
不需要擁有 `ALTER EXTENSION pg_search UPDATE` 許可權。

## Immich 配置

```text
DB_HOSTNAME=ictrek-pgv
DB_PORT=5432
DB_USERNAME=immich
DB_PASSWORD=immich
DB_DATABASE_NAME=immich
DB_VECTOR_EXTENSION=vectorchord
```

預設映象由打包指令碼從飛書發布表讀取 `pgv` 最新 tag 後寫入：

```text
swr.cn-southwest-2.myhuaweicloud.com/ictrek/pgv:<profile>_<pg-major>_YYYYMMDD
```

它滿足 Immich 當前檢查的擴充功能範圍：

```text
VectorChord/vchord: >=0.3 <2
pgvecto.rs/vectors: >=0.2 <0.4
pgvector/vector: >=0.5 <1
```

PGV 使用 PostgreSQL 17 和 `pg_search 0.25.11`，預設設定
`shared_preload_libraries=pg_search,pg_cron,vchord.so,vectors.so`。ARMv8.0/BM1688
及 64 KiB 頁系統必須先在對應裝置上透過執行測試，再升級已安裝例項。

## Nowen Video 配置

```text
NOWEN_DATABASE_HOST=pgv
NOWEN_DATABASE_PORT=5432
NOWEN_DATABASE_USER=nowen
NOWEN_DATABASE_PASSWORD=nowen_password
NOWEN_DATABASE_DBNAME=nowen_video
```

`NOWEN_DATABASE_HOST` 用 `pgv`（`vos_default` 網路別名 `pgv` / `ictrek-pgv` /
`shared-pgv` 三者等價，均指向本服務）。nowen-video 為 PostgreSQL-only 應用，
PGV 首次啟動時由 provision 指令碼自動建立 `nowen` 角色（非超級使用者）、
`nowen_video` 資料庫，並啟用 `uuid-ossp`、`vector`（必需）、`pg_trgm` 擴充功能，
隨後將庫與 `public` schema 的所有權和預設許可權授予 `nowen`。nowen 應用側
僅負責業務表遷移，不需要超級使用者許可權。

Nowen 的 PGV 側憑據可透過服務環境變數 `NOWEN_DB_USER`、`NOWEN_DB_PASSWORD`、
`NOWEN_DB_NAME` 覆蓋；當前安裝表單尚未單獨列出這些欄位。Nowen 應用側對應
`NOWEN_DATABASE_USER`、`NOWEN_DATABASE_PASSWORD`、`NOWEN_DATABASE_DBNAME`。
provision 每次啟動都會對齊密碼和授權，修改時需同步兩側配置。

## 資料持久化

Postgres 資料儲存在：

```text
${VOS_APP_STORAGE_PATH}/data
```

PGV 配置目錄對映到：

```text
${VOS_APP_STORAGE_PATH}/config
```

這兩個目錄由 VOS 在應用私有儲存下自動建立，不在安裝 UI 中單獨配置。

## PostgreSQL 17 資料遷移與 BM25 維護

在 VOS 中更新 PGV 即可。PGV 啟動前會自動識別現有資料：新安裝直接初始化
PostgreSQL 17，已有 PG17 直接啟動；檢測到 PG16 時，先在應用私有儲存中備份，
再恢復到獨立的 PG17 目錄並執行預置驗證，成功後才啟動新資料庫。
遷移失敗會阻止新庫啟動，原 PG16 資料仍留在 `data`，重試安裝會重新遷移。
若舊庫異常退出並遺留執行標記，需由管理員確認舊庫已停止並恢復後再重試。
舊庫和受保護的邏輯備份會保留在應用私有儲存中。使用者無需連線終端或執行 SQL。
PGV provision 會校驗 `pg_search 0.25.11`，並一次性重建舊 BM25 索引。
該過程會造成 PGV 暫時不可用；建議在低使用量時更新。技術細節見 PGV 倉庫的
`PG17-MIGRATION.md`。

AI Album 預設繼續使用自己的 PostgreSQL；其資料庫是否改接 PGV 是獨立的配置選擇。
PG17 接受新寫入後，舊 PG16 備份不能直接代替當前資料。

## DBX 自動連線

從 VOS 側邊欄開啟 PGV，使用 VOS admin 賬戶自動登入。DBX 在啟動時
自動建立或更新 `PGV PostgreSQL`（`pgv:5432`）和 `PGV Redis`
（`pgv-redis:6379`）連線，無需手填主機和密碼。原 PGV 資料庫、使用者、
宿主機連接埠與別名保持不變；Redis 也不佔用其他應用的別名。
連線設定和加密金鑰儲存在 `${VOS_APP_STORAGE_PATH}/viewer/dbx`，重啟和升級時保留。
共享資料庫管理頁僅向經服務端驗證的 VOS admin 賬戶開放。

## 原始碼與建置

原始碼統一維護在 [ictrektech/pgv](https://github.com/ictrektech/pgv)，
VAI 路徑為 `apps/pgv`，原 PGV 建置與遷移原始碼位於 `pgv/`。
PGV 與 DBX 使用同一套 VOS 打包和發布流程，資料庫映象可複用已發布版本。
內建 PostgreSQL 和 Redis 驅動不依賴線上外掛目錄；可在設定中手動重新整理可選外掛。

在使用 Traefik v3 的 VOS 上，從瀏覽器直接開啟應用根地址會跳轉到 VOS 應用頁面。嵌入頁面和 API 請求沿用原有路由。
