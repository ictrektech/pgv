# PGV API 與協議參考

本頁按 PGV 的 VOS 閘道說明接入。其他應用連線資料庫使用 PostgreSQL / Redis 協議；DBX HTTP 屬於管理員工作臺內部介面，會隨 DBX 版本變化。資料庫客戶端不能連線檢視器 HTTP 埠。VOS 登入身份、V-Scheduler Key 均不能替代資料庫密碼。

[協議地址](#pgv-api-protocols) · [VOS 鑑權](#pgv-api-auth) · [返回型別](#pgv-api-responses) · [錯誤與流式](#pgv-api-errors) · [只讀示例](#pgv-api-example) · [原生操作參考](#pgv-api-native)

<h2 id="pgv-api-protocols">1. 協議地址</h2>

- PostgreSQL：容器網路 `pgv:5432`；宿主預設 `<HOST>:25432`，由 ICTREK_PGV_PORT 調整。使用應用獨立資料庫、角色和資料庫密碼；VOS token 不是 PostgreSQL 密碼。SQL 結果、事務和 SQLSTATE 遵循 PostgreSQL 協議，不是 JSON 信封。
- Redis：`pgv-redis:6379`，不對映宿主埠；AUTH 使用當前注入的 VOS_REDIS_PASSWORD。DB 編號與字首僅隔離命名，不是許可權隔離。客戶端使用 RESP 而非 HTTP；不要誤接其他應用私有的佇列/Redis。
- 檢視器：VOS 路徑 `/app/com.ictrek.pgv`，容器8081/宿主預設25433；DBX 8082 僅容器迴環可達。閘道不提供外部資料庫管理 Key 或原生密碼登入。建庫、角色、擴充功能與目錄見「接入與建庫」。

<h2 id="pgv-api-auth">2. VOS 閘道會話</h2>

以下路徑相對 `/app/com.ictrek.pgv`，使用 VOS 的 HTTPS origin 並信任其證書。必須是經過 VOS 校驗、賬號名為 **admin** 的使用者；資料庫 owner 或持有模型 Key 不等於該許可權。會話請求仍會重新檢查 VOS 身份。

| 操作 | 請求 | 返回 |
| --- | --- | --- |
| POST /api/vos/login | 同源 Origin；JSON `access_token:string`，由 VOS OAuth 流程取得 | 200 `{assets:string}` 並設定 HttpOnly 的 pgv_vos_session cookie，本地會話最長12小時；assets 是外掛只讀資源票據，不是 API Key。 |
| GET /api/auth/check | 閘道會話 cookie | 200 `{authenticated:true,required:true,setup_required:false}`；沒有會話返回401。 |
| POST /api/auth/logout | 同源 Origin 與會話 cookie | 204 無正文，撤銷會話、外掛票據及推理訪問。 |
| 其他 /api/auth/* | 原生 setup/login/password 操作 | VOS 中返回403，不能照搬 DBX_PASSWORD / dbx_session 原生說明。 |

任意 DBX 請求附加 Bearer 不能替代閘道 cookie；VOS token 放在 login 的 JSON 中。HTTP API 和 WebSocket 均需會話，非 GET/HEAD 請求須同源 Origin。客戶端偽造身份頭無效。不要在文件或共享日誌中輸出 cookie、票據或 token。

<h2 id="pgv-api-responses">3. 常用管理操作與返回型別</h2>

JSON 按各 DTO 命名：connectionId、removedIds 等請求外層為 camelCase，ConnectionConfig 仍用 snake_case，不能整體自動改名。成功響應沒有通用 `{code,data}` 信封。

| 操作 | 請求 | HTTP200 成功正文 |
| --- | --- | --- |
| GET /api/connection/list | 無正文 | ConnectionResponse[]，含 id,name,db_type,host,port,username,database,save_password 等與可選 jdbc_dialect；已存憑據引用/脫敏值不是可複用的明文密碼。 |
| POST /api/connection/save | `{configs:ConnectionConfig[],removedIds?:string[]}` | JSON null，不是204。按 id 合併儲存，僅 removedIds 顯式刪除。 |
| POST /api/connection/test | `{config:ConnectionConfig,clientAttempt?:integer}` | JSON 字串測試訊息，不回傳密碼。 |
| POST /api/connection/test-info | 同 test | `{message:string,database_info?:object}`。 |
| POST /api/connection/connect | 同 test | JSON 字串連線標識；先連線再查詢。 |
| POST /api/query/execute | connectionId,database,sql 必填字串；可選 schema,catalog,executionId,clientSessionId,timeoutSecs,maxRows,fetchSize,pageSize,rowOffset,maxResultBytes；其他高階欄位按原生 DTO | QueryResult：columns:string[],rows:JSON[][],column_types:string[],column_sortables:boolean[],affected_rows:integer,execution_time_ms:integer，以及可選時間/型別/空間/延遲讀取後設資料。行與 columns 對齊，型別後設資料可能為空或較短。 |
| POST /api/query/cancel | `{executionId:string,cancel?:boolean}` 與可選 typeRecovery | `{requested:boolean,terminal:boolean,databaseTerminal?:boolean}`，須檢查實際結束/停止狀態；關閉瀏覽器不代表回滾或執行退出。 |
| GET /api/ai/configs | 會話 cookie | AI 配置陣列與受管 V-Scheduler 項，不返回可複用的廠商 Key。 |
| POST /api/ai/models | `{config:AIConfig}` | V-Scheduler 返回 `[{id:string,displayName:string}]`，按當前 VOS 賬號可見範圍篩選；其他 Provider 保留原生返回約定。 |

<h2 id="pgv-api-errors">4. 錯誤、流式、檔案與重試</h2>

閘道錯誤可能為純文字：401 會話缺失/過期，403 管理員或 Origin 校驗失敗，405 方法錯誤，502 後端不可達，503 V-Scheduler 發現/執行時不可用。先檢查 HTTP 狀態和 Content-Type，再解析 JSON。原生結構化 BackendError 包括 version,code,messageKey,messageParams,source,origin,operationOutcome，可選 detail,diagnostics,helpUrl,errorPosition,transactionOutcome；不要解析自然語言判斷錯誤。框架 JSON 校驗拒絕可能使用不同正文。

匯入/匯出/傳輸/SQL檔案/AI 任務可能使用 SSE、multipart、獨立取消和下載介面。保留 SSE 事件名、data 和終態，連線成功不等於任務完成。二進位制下載按 Content-Type/Content-Disposition 讀取；上傳實際檔案，不傳伺服器不可見的客戶端本地路徑。各寫操作不具備統一冪等鍵；超時後先核對執行與事務狀態，不能直接重放，也不能把斷網當成事務回滾。會話過期走 VOS 登入橋，不要重設資料庫密碼。

PGV VOS 在原生密碼關閉、僅迴環的邊界內禁用了受管 MCP 暴露，原生 DBX_PASSWORD / MCP Web 登入示例不適用。外部應用使用資料庫協議憑據，或明確支援的業務介面。

<h2 id="pgv-api-example">5. 只讀 HTTP 示例</h2>

通常瀏覽器會自動建立會話；管理員整合可使用同樣的序列。VOS_TOKEN 是當前 VOS OAuth token，不是模型廠商 Key。

```sh
export PGV_ORIGIN='https://<VOS-HOST>:1180'
export PGV_URL="$PGV_ORIGIN/app/com.ictrek.pgv"
umask 077
SESSION_DIR=$(mktemp -d)
trap 'rm -rf "$SESSION_DIR"' EXIT
printf '{"access_token":"%s"}' "$VOS_TOKEN" > "$SESSION_DIR/login.json"
curl --fail-with-body -c "$SESSION_DIR/cookies" -H "Origin: $PGV_ORIGIN" \
  -H 'Content-Type: application/json' --data-binary @"$SESSION_DIR/login.json" \
  "$PGV_URL/api/vos/login" -o "$SESSION_DIR/session.json"
curl --fail-with-body -b "$SESSION_DIR/cookies" "$PGV_URL/api/auth/check"
curl --fail-with-body -b "$SESSION_DIR/cookies" "$PGV_URL/api/connection/list"
curl --fail-with-body -b "$SESSION_DIR/cookies" -H "Origin: $PGV_ORIGIN" \
  -X POST "$PGV_URL/api/auth/logout"
```

<h2 id="pgv-api-native">6. 原生操作參考</h2>

以下離線文件說明 DBX 請求體，請疊加上述 VOS 路徑與會話約束。原生獨立部署登入、CLI 密碼登入與原生 MCP Web 設定不適用於此部署。區域性 data-grid OpenAPI 不代表所有 DBX 介面。

## 請求約定

- 欄位命名由具體 Rust 請求結構決定，既有 `camelCase`，也有連線配置使用的 `snake_case`；不要對整個 API 套用單一命名規則。
- `GET` 查詢引數通常使用 `snake_case`，例如 `connection_id`，但仍應以當前路由實現為準。
- 原生錯誤使用上述 BackendError，閘道拒絕可能是純文字。
- 匯出、匯入、資料傳輸、SQL 檔案和 AI 等長任務通常使用“啟動請求 + SSE 進度 + 取消/下載”組合，不是一個同步響應。

只有資料網格提取器當前提供受測試的區域性 OpenAPI 文件：`/api/query/data-grid-extractor-openapi.json`。它不覆蓋完整 DBX Web API，也不代表其它路由已經版本化。

## 連線相關 API

### 列出連線

```http
GET /api/connection/list
Cookie: pgv_vos_session=...
```

返回已儲存的連線配置。密碼等敏感資訊不會直接出現在返回 JSON 中。

### 儲存連線

連線按 `id` 增量寫入：請求中未出現的連線保持不變，因此多個客戶端共用同一個服務端時不會互相刪除
對方的連線；刪除連線透過可選的 `removedIds` 顯式宣告。

```http
POST /api/connection/save
Content-Type: application/json
Cookie: pgv_vos_session=...

{
  "configs": [
    {
      "name": "local-mysql",
      "db_type": "mysql",
      "host": "127.0.0.1",
      "port": 3306,
      "username": "root",
      "database": "app"
    }
  ],
  "removedIds": ["connection-to-delete"]
}
```

### 測試連線

```http
POST /api/connection/test
Content-Type: application/json

{
  "config": {
    "name": "temp",
    "db_type": "mysql",
    "host": "127.0.0.1",
    "port": 3306,
    "username": "root",
    "database": "app"
  }
}
```

### 建立連線

大多數資料類 API 會要求目標連線先處於已連線狀態。

```http
POST /api/connection/connect
Content-Type: application/json

{
  "config": {
    "id": "connection-id",
    "name": "local-mysql",
    "db_type": "mysql",
    "host": "127.0.0.1",
    "port": 3306,
    "username": "root",
    "database": "app"
  }
}
```

### 健康檢查

```http
POST /api/connection/check-health
Content-Type: application/json

{
  "connectionId": "connection-id"
}
```

## Schema API

### 列出表

```http
GET /api/schema/tables?connection_id=CONNECTION_ID&database=app&schema=
Cookie: pgv_vos_session=...
```

### 列出欄位

```http
GET /api/schema/columns?connection_id=CONNECTION_ID&database=app&schema=&table=users
Cookie: pgv_vos_session=...
```

### 讀取 Oracle 系觸發器

不需要先知道所屬表，可按觸發器型別發現物件。精確介面卡先篩選，再分頁：

```http
GET /api/schema/objects?connection_id=CONNECTION_ID&database=demo&schema=APP&object_types=TRIGGER&filter=audit&limit=100&offset=0&identity_mode=exact
```

所屬物件入口使用真實 parent owner/name；返回的觸發器 owner 可以不同：

```http
GET /api/schema/triggers?connection_id=CONNECTION_ID&database=demo&schema=DATA&table=ORDERS&identity_mode=exact
```

完整定義使用觸發器自身的 owner/name。此路由的 `table` 引數是原始碼物件名，不是父表：

```http
GET /api/schema/object-source?connection_id=CONNECTION_ID&database=demo&schema=APP&table=AUDIT_ORDERS&object_type=TRIGGER&identity_mode=exact
```

三項介面均接受可選 `identity_mode=exact` 和 `catalog`。省略模式時保持舊讀取合同；精確模式保留原始 owner/name，空格、引號等字元應 URL 編碼，不應 trim 或轉換大小寫。`catalog` 透傳給實際 provider，不替代 `schema`。

物件和原始碼響應可包含 `trigger.oracle_metadata`，所屬物件列表各項直接包含 `oracle_metadata`。版本 1 提供已核實的 engine、原始身份、作用域、獨立 parent、字串 object ID 及逐欄位 `reads` 狀態。`enabled` 是啟用狀態，`valid` 是獨立讀取的物件有效性；Schema/Database 作用域不填假父表。

exact 原始碼查詢成功且零行時，返回 `reads.identity.state="empty"`，保留已核實的引擎和原始目標。這隻表示當前可見範圍內無匹配物件，不推斷全庫不存在；查詢失敗和舊 provider 缺契約不能產生該證明。新建仍使用不帶 REPLACE 的 CREATE。

原始碼後設資料另含來源、格式、完整性及帶行列的編譯錯誤。缺失或 null 錯誤列表表示未知，不是成功讀到零錯誤。不完整或失敗的讀取不能作為替換基線；保留草稿，補齊字典訪問或更新 provider 後重讀。舊 Agent/外掛仍可按舊模式使用，但缺少新後設資料時不能證明 exact 身份。`DBMS_METADATA` 可能附帶同目標的狀態語句；匯出原文和單定義儲存內容分別處理。

其他常用 Schema 路由包括：

- `/api/schema/databases`
- `/api/schema/schemas`
- `/api/schema/indexes`
- `/api/schema/foreign-keys`
- `/api/schema/ddl`

## SQL 查詢 API

### 執行單條語句

```http
POST /api/query/execute
Content-Type: application/json

{
  "connectionId": "connection-id",
  "database": "app",
  "sql": "select id, name from users limit 10"
}
```

響應示例：

```json
{
  "columns": ["id", "name"],
  "rows": [[1, "Ada"], [2, "Lin"]]
}
```

相關路由：

| 路由 | 作用 |
| --- | --- |
| `/api/query/execute-multi` | 一次請求執行多個結果集 |
| `/api/query/execute-batch` | 執行語句列表 |
| `/api/query/cancel` | 取消正在執行的查詢 |
| `/api/query/build-table-select-sql` | 生成表瀏覽 SQL |

### 準備 Oracle 系觸發器的單個定義

`POST /api/query/prepare-oracle-trigger-sql` 的請求體為 `{ "input": ... }`。input 包含 `databaseType`（`oracle`、`oceanbase-oracle` 或 `dameng`）、原始 `owner`/`name`、`source` 和 `purpose`（`inspect`、`create` 或 `replace`）。返回單個規範化 `definition`、解析後的 `header`，以及獨立的內聯/匯出啟用狀態。`comparisonSource` 僅用於讀回比較：規範化已確認的宣告包裝，保留頭部其餘內容、正文、註釋及字串換行；執行時使用 `definition`。該介面只准備 SQL；核對當前物件、許可權和併發變化後，沿正常查詢介面執行。

建立和替換還需傳入已核實的 `binding`：`scope` 為 `TABLE`、`VIEW`、`SCHEMA`、`DATABASE` 或 `TIMER`；適用時帶真實 parent `owner`/`name`，Oracle 容器作用域另帶已核實的 `pluggable`。省略的 ON 限定只從該繫結補全。替換還需傳入期望保全的 `enabled`。新建生成不帶 OR REPLACE 的 CREATE；Oracle/已驗證 OB 將狀態保全在定義內，DM 返回的 `requiresStateRestore` 表示需要另行預覽和核實原生狀態步驟。`allowExportAppendix` 僅用於檢視可信後設資料匯出；寫入用途拒絕該選項及額外 SQL。

`structuredEditable` 表示完整定義的頭部能否由時機、事件和正文表單無損表達。值為 false 或缺失時，結構修改須使用完整原始碼入口；只有 `TRIGGER_BODY` 不能證明可以安全重建定義。

## Redis API

Redis 瀏覽和命令執行使用獨立路由。

```http
POST /api/redis/execute-command
Content-Type: application/json

{
  "connectionId": "redis-id",
  "db": 0,
  "command": "GET mykey"
}
```

其他常見 Redis 路由：

- `/api/redis/scan-keys`
- `/api/redis/get-value`
- `/api/redis/set-string`
- `/api/redis/delete-key`

## MongoDB API

MongoDB 路由都是 `POST` 請求，使用 JSON 請求體。

### 列出集合

```http
POST /api/mongo/list-collections
Content-Type: application/json

{
  "connectionId": "mongo-id",
  "database": "app"
}
```

### 查詢文件

```http
POST /api/mongo/find-documents
Content-Type: application/json

{
  "connectionId": "mongo-id",
  "database": "app",
  "collection": "users",
  "skip": 0,
  "limit": 20,
  "filter": "{}"
}
```

其他 MongoDB 路由還包括 `aggregate-documents`、`insert-documents`、`update-documents`、`delete-documents` 等。


## 寫入、安全和檔案邊界

- API 認證只證明請求來自已登入會話，不會替代資料庫許可權
- 查詢、匯入和傳輸路徑會繼續檢查連線只讀保護；生產保護和 SQL 風險策略在對應核心路徑中執行
- 瀏覽器上傳的表匯入和 SQL 檔案會寫入伺服器臨時目錄，不是瀏覽器電腦的原始路徑
- Web 匯出先生成伺服器臨時檔案，再透過下載路由返回並清理
- 反向代理應保留 Cookie、SSE 流和較長請求超時，並限制公網暴露範圍

## 示例指令碼

倉庫內示例：

- [examples/web-api/automation.sh](https://github.com/t8y2/dbx/tree/main/examples/web-api/automation.sh)
- [examples/docker/docker-compose.yml](https://github.com/t8y2/dbx/tree/main/examples/docker/docker-compose.yml)
- [examples/cli/basic-workflow.sh](https://github.com/t8y2/dbx/tree/main/examples/cli/basic-workflow.sh)

## 其他路由分組

Web 後端還為介面提供了更多路由，例如：

- `/api/export/*`：匯出與下載
- `/api/import/*`：表匯入
- `/api/transfer/*`：資料傳輸任務
- `/api/ai/*`：內建 AI 助手
- `/api/agents/*`、`/api/jdbc/*`：驅動管理
- `/api/history/*`、`/api/saved-sql/*`：編輯器狀態

完整路由列表見倉庫中的 `crates/dbx-web/src/main.rs`。
