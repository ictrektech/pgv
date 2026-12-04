# 接入 PGV

PGV 提供 PostgreSQL 17（包含向量、搜尋等擴充功能）和獨立共享 Redis。資料庫連接器用於檢視和管理資料；本頁說明其他 VOS 應用如何接入。左側的完整文件庫保留使用者說明、建置發布、遷移恢復、部署驗證和所有安裝設定，均隨當前版本離線提供。

先在 VOS 安裝並啟動 `com.ictrek.pgv`，按裝置架構選擇一個 profile：`amd-cpu` 或 `arm-cpu`。接入應用的安裝包應宣告對 PGV 的依賴；打包時從最新已發布版本解析依賴，不寫猜測版本。資料庫服務和 provision 成功後再啟用業務應用。

## 1. 地址和連線方式

| 服務 | 同一 `vos_default` 網路 | 宿主機存取 | 說明 |
| --- | --- | --- | --- |
| PostgreSQL | `pgv:5432` | `<VOS主機>:25432` | `ictrek-pgv`、`shared-pgv` 是相容別名；宿主機連接埠可由 `ICTREK_PGV_PORT` 覆蓋 |
| Redis | `pgv-redis:6379` | 不釋出宿主機連接埠 | 另一個別名為 `ictrek-pgv-redis` |
| 資料庫連接器 | VOS → PGV → 資料庫連接器 | 除錯埠 `25433`，可由 `PGV_VIEWER_PORT` 覆蓋 | 透過 VOS HTTPS 閘道及管理員登入橋接使用 |

其他應用的容器必須加入外部網路 `vos_default`。不要填寫 `localhost`（它指向應用容器自身），也不要使用裸 `postgres` 或 `redis`，以免連到平臺或其他應用的資料庫。PGV 不替換 VOS 自帶的 Postgres，不註冊 `hybrag-redis`。

```yaml
services:
  my-app:
    # 填写应用实际镜像与环境变量
    networks: [vos_default]
networks:
  vos_default:
    external: true
```

PostgreSQL 通用連線串：

```text
postgresql://myapp:<独立应用密码>@pgv:5432/myapp
```

密碼放進 URI 時必須進行 URL 編碼。應用也可以分別配置 host、port、user、password 和 database，避免編碼歧義。內網示例不啟用 TLS；容器網路外連線應按部署網路與訪問策略配置。

## 2. 初始賬戶、密碼和預設資料庫

以下是**軟體初始值**，不是當前安裝的實時憑據。在安裝設定中覆蓋後，以覆蓋值為準；不要把這些業務預設密碼誤認為 VOS 登入密碼。

| 用途 | 資料庫 | 使用者名稱 | 初始密碼／來源 | 許可權 |
| --- | --- | --- | --- | --- |
| PGV 管理 | `postgres` | `postgres`（可由 `POSTGRES_SUPERUSER` 覆蓋） | VOS 注入的 `VOS_POSTGRES_PASSWORD`，沒有另一套固定密碼 | 超級使用者，僅管理使用 |
| WeKnora / HybRAG | `WeKnora`，大小寫敏感 | `weknora` | `weknora` | 普通使用者、該庫 owner |
| Immich | `immich` | `immich` | `immich` | 預設超級使用者，可用 `IMMICH_DB_SUPERUSER` 調整 |
| Nowen Video | `nowen_video` | `nowen` | `nowen_password` | 普通使用者、該庫 owner |
| Redis | 預設使用 DB `0`；可分配 `0–15` | 無需顯式使用者名稱；ACL 使用者為 `default` | VOS 注入的 `VOS_REDIS_PASSWORD`，沒有獨立固定密碼 | 例項共享訪問 |

`template0`、`template1` 是 PostgreSQL 系統模板，不是業務資料庫。Redis 的 DB 編號是預先存在的邏輯空間，不需要 `CREATE DATABASE`。

需要 VOS 注入的密碼時，由管理員從當前主機的受保護配置提供給接入應用；本指南不會讀取或顯示主機實際密碼。聯結器已透過注入的憑據自動開啟 PG 和 Redis，管理員無需手填。缺少 Redis 密碼時服務拒絕啟動，不回退到無密碼模式。

PGV 每次 provision 都會建立或補齊預置庫、角色、擴充功能和許可權，並按 `WEKNORA_DB_*`、`IMMICH_DB_*`、`NOWEN_DB_*` 配置對齊這些角色的密碼。修改預置賬戶應同時修改 PGV 安裝設定和業務應用配置，避免只用 SQL 改密碼後又被 provision 覆蓋。應用自建角色（例如既有 V-Scheduler 角色）保留自己的憑據。

## 3. 為新應用建立獨立 PostgreSQL 資料庫

不要讓新應用共用預置業務庫，也不要把 `postgres` 超管賬戶作為應用執行賬戶。

1. 在“資料庫連接器”中使用自動開啟的 `PGV PostgreSQL` 管理連線，連線到 `postgres` 庫。
2. 把下列示例使用者名稱、資料庫名和佔位密碼替換為應用自己的值。**分次執行**，`CREATE DATABASE` 不可放在事務中。

```sql
CREATE ROLE myapp LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
  PASSWORD 'replace_with_a_unique_password';
```

```sql
CREATE DATABASE myapp OWNER myapp;
```

3. 在聯結器中新增到 `myapp` 庫的 PostgreSQL 連線，先使用管理員身份完成需要的擴充功能配置；連線地址仍為 `pgv:5432`。如果使用 psql，改用 `-d myapp`；`\connect` 是 psql 命令，不能直接貼上到普通 SQL 編輯器。

```sql
-- 在新建的 myapp 库中执行；按实际需求选择扩展。
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
GRANT USAGE, CREATE ON SCHEMA public TO myapp;
```

4. 再用應用自己的 `myapp` 使用者連線 `myapp` 庫，執行其 ORM / schema 遷移。角色與資料庫建立命令僅在首次執行，名稱已存在時先檢查，不要刪除既有庫。

```text
DB_HOST=pgv
DB_PORT=5432
DB_USER=myapp
DB_PASSWORD=<独立应用密码>
DB_NAME=myapp
```

使用哪個環境變數名由接入應用決定；上述通用變數不會替應用自動修改配置。驗證連線：

```sql
SELECT current_database(), current_user, version();
SELECT extname, extversion FROM pg_extension ORDER BY extname;
```

預設聯結器開啟 `postgres`；可用 `PGV_VIEWER_DB_NAME` 改為已存在的業務庫。修改預設開啟的庫不會自動建庫。

## 4. 已支援應用的配置

### WeKnora / HybRAG

```text
DB_HOST=ictrek-pgv
DB_PORT=5432
DB_USER=weknora
DB_PASSWORD=weknora
DB_NAME=WeKnora
RETRIEVE_DRIVER=postgres
```

使用覆蓋過的使用者名稱、密碼、庫名時同步替換。PGV 為該庫建立 `uuid-ossp`、`vector`、`pg_trgm`，映象提供時建立 `pg_search`；擴充功能升級由 PGV 超管負責，業務使用者不需要 `ALTER EXTENSION` 許可權。HybRAG 仍保留自己的 Redis，改接共享 Redis 需單獨遷移資料。

### Immich / AI Album

```text
DB_HOSTNAME=ictrek-pgv
DB_PORT=5432
DB_USERNAME=immich
DB_PASSWORD=immich
DB_DATABASE_NAME=immich
DB_VECTOR_EXTENSION=vectorchord
```

預建擴充功能：`uuid-ossp`、`unaccent`、`cube`、`earthdistance`、`pg_trgm`、`vector`、`vchord`、`vectors`。Immich 預設角色具備超級許可權，以支援備份恢復與擴充功能管理。AI Album 預設仍使用自己的 PostgreSQL；現有資料遷移到 PGV 的停機、PG14 匯出恢復及資源驗證步驟見“PG16 → PG17 與恢復”完整文件的 AI Album 章節，不能只改地址就認為遷移完成。

### Nowen Video

```text
NOWEN_DATABASE_HOST=pgv
NOWEN_DATABASE_PORT=5432
NOWEN_DATABASE_USER=nowen
NOWEN_DATABASE_PASSWORD=nowen_password
NOWEN_DATABASE_DBNAME=nowen_video
```


Nowen 的 PGV 側覆蓋變數是 `NOWEN_DB_NAME`、`NOWEN_DB_USER`、`NOWEN_DB_PASSWORD`；當前安裝表單沒有單獨列出這些欄位，需在 PGV 服務環境中配置，並與 Nowen 應用側 `NOWEN_DATABASE_*` 同步。

預建 `uuid-ossp`、`vector`、`pg_trgm`；Nowen 使用普通使用者執行業務表遷移。

## 5. 接入共享 Redis

```text
REDIS_ADDR=pgv-redis:6379
REDIS_PASSWORD=<当前 VOS_REDIS_PASSWORD>
REDIS_DB=<为应用分配的 0–15 编号>
REDIS_PREFIX=myapp:
```

在 VOS 應用的 Compose 中，可以直接引用平臺注入變數，無需把主機密碼寫進原始碼或文件：

```yaml
environment:
  REDIS_ADDR: pgv-redis:6379
  REDIS_PASSWORD: ${VOS_REDIS_PASSWORD:?VOS_REDIS_PASSWORD is required}
  REDIS_DB: "1"
  REDIS_PREFIX: "myapp:"
```

URI 形式（密碼應 URL 編碼；客戶端不要求使用者名稱時可使用第二種）：

```text
redis://default:<VOS_REDIS_PASSWORD>@pgv-redis:6379/0
redis://:<VOS_REDIS_PASSWORD>@pgv-redis:6379/0
```

不同應用分配不同 DB 編號，併為鍵設定獨立字首；DB / 字首只是命名隔離，不是訪問控制。實際變數名與字首是否自動附加由客戶端實現決定。Redis 無需 SQL 建庫，選擇 DB 後寫入鍵即可使用。Redis Cluster 客戶端若要求叢集能力，不能直接當作本服務的接入方式。

本例項開啟 AOF、每秒同步，採用 `noeviction`，以免快取淘汰刪除任務佇列或流記錄；儲存不足等寫入失敗仍需由業務應用處理。不要在共享例項中執行 `FLUSHALL`，也不要對其他應用的 DB 執行 `FLUSHDB`。在聯結器選擇 Redis 連線可使用驅動提供的 SQL 檢視檢視鍵：

```sql
SELECT * FROM keys;
```

這是 DBX Redis 驅動的查詢方式，原生 Redis 客戶端仍使用 Redis 命令。連通性檢查可使用原生客戶端的 `PING` 和 `SELECT <編號>`。

HybRAG 現有安裝連線 `hybrag-redis`。切換到 `pgv-redis` 前，需暫停依賴 Redis 的任務，遷移舊佇列／會話資料，更新 `REDIS_ADDR` 與密碼，確認新例項和應用健康後再停用舊例項；PGV 安裝不會自動切換其他應用。

## 6. 持久化、升級和排障

| 路徑（相對 `VOS_APP_STORAGE_PATH`） | 內容 |
| --- | --- |
| `data` | 原有 PostgreSQL 資料目錄 |
| `config` | PostgreSQL 配置 |
| `redis` | Redis AOF 資料 |
| `viewer` | 聯結器設定、加密憑據及金鑰；備份時一起儲存 |
| `data-pg16-backup`、`pgv-migration-backups` | PG16 → PG17 升級保留的舊目錄與受保護邏輯備份 |

- 新裝直接初始化 PG17；已有 PG17 直接啟動；PG16 按實際資料版本自動備份並恢復到獨立 PG17 後驗證切換。失敗時保留舊資料並停止新庫，不能把 `.partial` 或零位元組檔案當作備份。
- PG17 開始寫入後，舊 PG16 目錄不能直接作為當前資料回滾。完整遷移、PostGIS / pg_ivm、BM25 重建、獨立離線備份和 `recover-pg16.sh` 的使用均在文件庫中保留。
- 預置賬戶鑑權失敗：核對 PGV 安裝設定是否覆蓋預設密碼，以及 provision 是否成功；容器連線失敗：確認 `vos_default`、服務別名和內部埠；Redis 鑑權失敗：確認與當前主機注入密碼一致。
- 超管維護可重新整理預置庫的許可權和擴充功能，不刪除現有業務資料。V-Scheduler 等自建庫由應用自己維護，不會因為安裝 PGV 就自動建立。
- 當前 PG17 映象包含搜尋、向量與空間擴充功能；具體版本、ARM / BM1688 / 64 KiB 裝置驗證邊界，以及歷史門禁結果均保留在完整文件，不把構建成功等同於所有硬體驗證。

## 完整文件庫

左側可繼續閱讀隨本版本打包的完整使用者說明、PGV 映象與釋出說明、PG16 → PG17 遷移恢復、VOS 部署和完整安裝設定。原文保留其原有語言與歷史驗證範圍；歷史 PG16 操作不能直接套用到當前 PG17。倉庫中的指令碼連結指向原始碼，網頁展示不會執行命令或修改資料庫。

## 外掛商店與自定義擴充功能

資料庫連接器保留 DBX 外掛中心，可安裝簽名校驗透過且匹配當前架構的 S3、Kubernetes、LDAP 等擴充功能。外掛工作臺保留原有 iframe 沙箱與 Host API 許可權控制。自有外掛可使用 Go SDK 編寫原生側車、TypeScript/Vite 編寫前端，在開發機編譯後打成已簽名 `.dbxp` 包，透過外掛中心安裝；也可以新增自有外掛倉庫與可信公鑰。預設不開放未簽名外掛的 HTTP 安裝。外掛及金鑰儲存在 `viewer/dbx` 下，備份時需保留整個目錄。原生側車以容器普通使用者執行，不等同於作業系統沙箱。

## AI SQL 助手與模型選擇

開啟資料庫連接器中的 AI 助手，在模型下拉選單選擇 **V-Scheduler** 下的模型；每次開啟列表立即重新整理，展開且頁面可見時每 15 秒同步新增和移除的模型。僅顯示當前 VOS 賬號可見、支援文字對話的模型，保留完整模型 ID，不會把向量、重排或影象生成模型當成 SQL 助手。模型憑據和排程規則由 V-Scheduler 統一管理，PGV 不需要重複配置 API Key；SQL 執行仍保留 DBX 的確認與安全檢查。PGV 安裝不依賴 V-Scheduler；沒有 Scheduler 時仍可手動配置其他 AI 提供方，資料庫和接入指南也可獨立使用。之後安裝 Scheduler，再開啟模型列表即可發現，無需重灌 PGV。Scheduler 不可用時僅該來源顯示模型發現或呼叫錯誤。
