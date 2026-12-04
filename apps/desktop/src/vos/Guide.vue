<script setup lang="ts">
import {computed,ref} from 'vue';
import {marked} from 'marked';
import guideZh from './pgv-guide.zh.md?raw';
import guideEn from './pgv-guide.en.md?raw';
import guideZhTW from './pgv-guide.zh-TW.md?raw';
import apiZh from './pgv-api.zh.md?raw';
import apiEn from './pgv-api.en.md?raw';
import apiZhTW from './pgv-api.zh-TW.md?raw';
import manualZh from '../../../../ictrek.app/src/README.zh-CN.md?raw';
import manualEn from '../../../../ictrek.app/src/README.en.md?raw';
import manualZhTW from '../../../../ictrek.app/src/README.zh-TW.md?raw';
import imageNotes from '../../../../pgv/README.md?raw';
import migration from '../../../../pgv/PG17-MIGRATION.md?raw';
import deployment from '../../../../VOS.md?raw';
import config from '../../../../ictrek.app/src/configs.yml?raw';
import {syncVosState} from './bridge';
import {localeFromLanguageTag, type Locale} from '@/i18n';
import { dbxWebBasePath, PGV_APP_PATH, webPath } from '@/lib/common/webPath';
const logo = webPath('/pgv-logo.svg');
const connectorHref = dbxWebBasePath().slice(0, -PGV_APP_PATH.length) + '/#/app/app-drawer/com.ictrek.pgv/pgv';
const locale=ref<Locale>('zh-CN'), selected=ref('guide');
void syncVosState(state=>{
  const next=localeFromLanguageTag(state.locale);
  if(next){
    locale.value=next;
    document.documentElement.lang=next;
  }
  if(state.theme)document.documentElement.classList.toggle('dark',state.theme==='dark');
});
const labels={
  'zh-CN': { heading: '接入指南', connector: '数据库连接器', nav: '指南文档', guide: '接入与建库', api: 'API 与协议参考', manual: '完整用户说明', images: '镜像构建与发布', deployment: 'VOS 部署与回退', config: '完整安装配置', copy: '复制', copied: '已复制' },
  'zh-TW': { heading: '接入指南', connector: '資料庫連接器', nav: '指南文件', guide: '接入與建立資料庫', api: 'API 與協定參考', manual: '完整使用者說明', images: '映像建置與發布', deployment: 'VOS 部署與復原', config: '完整安裝設定', copy: '複製', copied: '已複製' },
  en: { heading: 'Integration Guide', connector: 'Database Connector', nav: 'Guide documents', guide: 'Connect & create databases', api: 'API & protocol reference', manual: 'Complete user manual', images: 'Images & releases', deployment: 'VOS deployment & rollback', config: 'Complete install configuration', copy: 'Copy', copied: 'Copied' },
  ja: { heading: '連携ガイド', connector: 'データベースコネクタ', nav: 'ガイド文書', guide: '接続とデータベースの作成', api: 'API とプロトコルのリファレンス', manual: 'ユーザーマニュアル', images: 'イメージのビルドとリリース', deployment: 'VOS のデプロイとロールバック', config: 'インストール設定', copy: 'コピー', copied: 'コピーしました' },
  ko: { heading: '연동 가이드', connector: '데이터베이스 커넥터', nav: '가이드 문서', guide: '연결 및 데이터베이스 생성', api: 'API 및 프로토콜 참조', manual: '사용자 설명서', images: '이미지 빌드 및 릴리스', deployment: 'VOS 배포 및 롤백', config: '전체 설치 설정', copy: '복사', copied: '복사됨' },
  ru: { heading: 'Руководство по интеграции', connector: 'Подключение к базам данных', nav: 'Документы руководства', guide: 'Подключение и создание баз данных', api: 'Справочник по API и протоколам', manual: 'Руководство пользователя', images: 'Сборка и публикация образов', deployment: 'Развёртывание и откат VOS', config: 'Полная конфигурация установки', copy: 'Копировать', copied: 'Скопировано' },
  fr: { heading: 'Guide d’intégration', connector: 'Connecteur de bases de données', nav: 'Documents du guide', guide: 'Connexion et création de bases', api: 'Référence des API et protocoles', manual: 'Manuel utilisateur', images: 'Création et publication des images', deployment: 'Déploiement et restauration VOS', config: 'Configuration d’installation complète', copy: 'Copier', copied: 'Copié' },
};
const text=computed(()=>labels[locale.value as keyof typeof labels]??labels.en);
const documents=computed(()=>[
{id:'guide',title:text.value.guide,content:locale.value==='zh-TW'?guideZhTW:locale.value==='zh-CN'?guideZh:guideEn},
{id:'api',title:text.value.api,content:locale.value==='zh-TW'?apiZhTW:locale.value==='zh-CN'?apiZh:apiEn},
{id:'manual',title:text.value.manual,content:locale.value==='zh-TW'?manualZhTW:locale.value==='zh-CN'?manualZh:manualEn},
{id:'images',title:text.value.images,content:imageNotes},
{id:'migration',title:'PG16 → PG17',content:migration},
{id:'deployment',title:text.value.deployment,content:deployment},
{id:'config',title:text.value.config,content:'```yaml\n'+config+'\n```'}]);
// Only bundled repository documents are rendered; no remote or user-supplied HTML.
const content=computed(()=>marked.parse(documents.value.find(d=>d.id===selected.value)?.content||'',{async:false}));
const page=ref<HTMLElement>();
function select(id:string){selected.value=id;page.value?.scrollTo({top:0});}
async function copy(event:MouseEvent){const button=(event.target as HTMLElement).closest('button[data-copy]');if(button){await navigator.clipboard.writeText(button.parentElement?.querySelector('code')?.textContent||'');button.textContent=text.value.copied;}}
const html=computed(()=>content.value.replace(/<pre>/g,`<div class="pgv-code"><button data-copy>${text.value.copy}</button><pre>`).replace(/<\/pre>/g,'</pre></div>'));
</script>
<template>
<main ref="page" class="pgv-guide">
<header><img :src="logo" alt="PGV" width="48" height="48"><div><h1>PGV · {{text.heading}}</h1><p>PostgreSQL 17 · Redis · VOS</p></div><a :href="connectorHref" target="_top">{{text.connector}}</a></header>
<div class="pgv-guide-layout"><nav :aria-label="text.nav"><button v-for="doc in documents" :key="doc.id" :aria-current="selected===doc.id?'page':undefined" @click="select(doc.id)">{{doc.title}}</button></nav><article @click="copy" v-html="html" /></div>
</main>
</template>
<style>
.pgv-guide{height:100vh;overflow:auto;background:var(--background,#f8fafc);color:var(--foreground,#172033);font:14px/1.8 system-ui}.pgv-guide header{display:flex;gap:16px;align-items:center;padding:24px max(24px,calc((100vw - 1180px)/2));border-bottom:1px solid #94a3b844}.pgv-guide h1{font-size:23px;font-weight:650}.pgv-guide header p{color:#64748b}.pgv-guide header a{margin-left:auto;color:#2563eb;white-space:nowrap}.pgv-guide-layout{display:grid;grid-template-columns:210px minmax(0,1fr);gap:36px;max-width:1180px;margin:auto;padding:28px 24px}.pgv-guide nav{display:flex;flex-direction:column;gap:8px;align-self:start;position:sticky;top:24px}.pgv-guide nav button{text-align:left;padding:10px 12px;border-radius:8px;cursor:pointer}.pgv-guide nav button[aria-current]{background:#dbeafe;color:#1d4ed8}.pgv-guide article{min-width:0;overflow-wrap:anywhere}.pgv-guide article h1{margin:0 0 20px}.pgv-guide article h2{font-size:20px;font-weight:650;margin:30px 0 14px}.pgv-guide article h3{font-size:16px;font-weight:650;margin:22px 0 10px}.pgv-guide article p,.pgv-guide article ul,.pgv-guide article ol{margin:12px 0}.pgv-guide article ul{list-style:disc;padding-left:24px}.pgv-guide article ol{list-style:decimal;padding-left:24px}.pgv-guide table{display:block;overflow-x:auto;border-collapse:collapse;margin:18px 0;font-size:13px}.pgv-guide th,.pgv-guide td{border:1px solid #94a3b855;padding:8px 12px;text-align:left}.pgv-guide th{background:#94a3b818}.pgv-code{position:relative;margin:16px 0}.pgv-code pre{background:#94a3b815;border:1px solid #94a3b844;border-radius:10px;padding:38px 16px 16px;overflow:auto;line-height:1.7;font-size:12px}.pgv-code button{position:absolute;right:8px;top:6px;padding:2px 8px;border:1px solid #94a3b855;border-radius:5px;cursor:pointer}.pgv-guide a{color:#3b82f6}@media(max-width:760px){.pgv-guide-layout{grid-template-columns:1fr}.pgv-guide nav{position:static;flex-direction:row;flex-wrap:wrap}.pgv-guide header{padding:18px}.pgv-guide h1{font-size:18px}}
</style>
