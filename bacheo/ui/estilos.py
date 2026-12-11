"""Estilos legibles en escritorio y dispositivos móviles."""

CSS = r"""
[data-testid="stMainBlockContainer"] {
  padding-bottom: 1.3rem !important;
}
.block-container {
  max-width: 1510px !important;
  padding-left: 2rem !important;
  padding-right: 2rem !important;
  overflow: visible;
}
.bi-identity {
  display:flex; align-items:center; gap:15px;
  padding: 8px 0 6px; min-height:66px;
}
.bi-emblem {
  border-radius:12px; background:#1b4965; color:#fff;
  font-size:1.65rem; padding:9px 12px; line-height:1.35;
}
.bi-brand {font-size:1.60rem; font-weight:800; letter-spacing:-.025em; line-height:1.24; color:inherit;}
.bi-claim {font-size:.89rem; opacity:.75; margin-top:2px; color:inherit;}
.bi-subline {font-size:.83rem; opacity:.77; margin:2px 0 12px; letter-spacing:.025em; color:inherit;}
.bi-hero {
  background:linear-gradient(110deg,#103b59,#1e7682);
  color:#fff; border-radius:15px; padding:18px 24px;
  margin:8px 0 20px;
}
.bi-hero h1 {font-size:1.64rem; color:#fff; margin:3px 0 7px; line-height:1.26;}
.bi-hero p {font-size:.95rem; color:#ecf5f7; line-height:1.5; margin:0; max-width:1100px;}
.bi-kicker {font-size:.82rem; color:#c4edf4; font-weight:700; letter-spacing:.1em;}
.bi-hairline {border-top:1px solid rgba(127,139,148,.28); margin:7px 0 12px;}
/* Las métricas utilizan el fondo y el contraste de la configuración de Streamlit. */
[data-testid="stMetric"] {min-width:0;}
div[data-testid="stPageLink"] a {font-weight:600; text-align:center; border-radius:8px; padding:.3rem .4rem;}
/* V3.6: navegación nativa de Streamlit en la barra superior.
   Ya no se intenta fijar un st.container dentro de la zona desplazable. */
.bi-blog-kicker {font-size:.86rem; font-weight:750; letter-spacing:.085em;
  color:#238c95; text-transform:uppercase; margin:3px 0 10px;}
.bi-blog-intro {font-size:1.05rem; line-height:1.72; max-width:760px;
  opacity:.92; margin:0 0 16px;}
.bi-blog-lead {font-size:1.03rem; line-height:1.7; opacity:.9; max-width:730px;}
.bi-hero--landing {padding:36px 38px; margin:16px 0 32px;}
.bi-hero--landing h1 {font-size:2.3rem; max-width:780px; line-height:1.17;}
.bi-hero--landing p {font-size:1.06rem; max-width:750px;}
.bi-section-label {font-size:.88rem; letter-spacing:.03em; opacity:.7; margin-top:10px;}
.bi-blog-note {font-size:.9rem; opacity:.77; line-height:1.65;}
@media(max-width:790px) {

 .block-container {padding-left:.9rem !important; padding-right:.9rem !important;}
 .bi-brand {font-size:1.32rem;}
 .bi-identity {gap:10px;}
 .bi-hero {padding:15px 17px;}
 .bi-hero h1 {font-size:1.35rem;}
 .bi-hero--landing {padding:22px 20px;}
 .bi-hero--landing h1 {font-size:1.65rem;}
}


/* Semáforo público compacto: solo título, nombres y conteos (2 x 2). */
.bi-traffic-card {
  border:1px solid rgba(130,140,150,.24);
  border-radius:10px;
  padding:.62rem .78rem;
  margin:0 0 .58rem;
  background:rgba(128,137,146,.045);
}
.bi-traffic-title {
  font-size:.96rem; font-weight:700; line-height:1.3;
  margin:0 0 .42rem; color:inherit;
}
.bi-traffic-list {
  display:grid;
  grid-template-columns:repeat(2,minmax(0,1fr));
  gap:.34rem .72rem;
}
.bi-traffic-row {
  display:flex; align-items:center; min-width:0;
  gap:.4rem; padding:.12rem 0;
}
.bi-traffic-dot {
  width:10px; height:10px; flex:0 0 10px;
  border-radius:50%;
}
.bi-traffic-dot--alta {background:#dc2626;}
.bi-traffic-dot--media {background:#f59e0b;}
.bi-traffic-dot--baja {background:#16a34a;}
.bi-traffic-dot--pendiente {background:#3b82f6;}
.bi-traffic-name {
  font-size:.84rem; line-height:1.3; min-width:0;
  overflow-wrap:break-word;
}
.bi-traffic-count {
  font-size:.84rem; font-variant-numeric:tabular-nums;
  margin-left:auto; text-align:right; padding:0;
  min-width:1.2rem;
}
@media(max-width:700px) {
  .bi-traffic-card {padding:.57rem .68rem;}
  .bi-traffic-list {gap:.32rem .48rem;}
  .bi-traffic-row {gap:.32rem;}
  .bi-traffic-name,.bi-traffic-count {font-size:.82rem;}
}

/* Mobile: filas reacomodadas en una columna legible, sin palabras letra a letra. */
@media (max-width: 700px) {

  .block-container {padding-inline: .7rem !important; max-width:100% !important;}
  .bi-identity {min-height:0; align-items:center; gap:10px; flex-wrap:nowrap; margin-top:.35rem;}
  .bi-identity > div:last-child {min-width:0; flex:1;}
  .bi-brand {font-size:1.22rem; line-height:1.26; overflow-wrap:break-word;}
  .bi-claim {font-size:.84rem; line-height:1.45; overflow-wrap:break-word;}
  .bi-subline {font-size:.77rem; line-height:1.5; letter-spacing:.005em;}
  .bi-emblem {font-size:1.18rem; padding:7px 9px; flex-shrink:0;}
  .bi-hero, .bi-hero--landing {padding:20px 17px; margin:9px 0 19px;}
  .bi-hero h1, .bi-hero--landing h1 {font-size:1.48rem; line-height:1.25;}
  .bi-hero p, .bi-hero--landing p {font-size:.95rem; line-height:1.58;}
  .bi-blog-intro, .bi-blog-lead {font-size:.97rem; line-height:1.62;}
  [data-testid="stHorizontalBlock"] {row-gap:1.05rem !important;}
  [data-testid="stHorizontalBlock"] > [data-testid="column"] {
    min-width:0 !important; max-width:100% !important;
    width:100% !important; flex:1 1 100% !important;
  }
  [data-testid="stMetric"] {min-width:0 !important; overflow:visible;}
  [data-testid="stMetricLabel"] {white-space:normal !important; line-height:1.4;}

  .stApp, .main, [data-testid="stAppViewContainer"] {overflow-x:hidden;}
  h1,h2,h3,h4,p,li {overflow-wrap:break-word; word-break:normal; hyphens:auto;}
}

/* V4.1: indicadores y ranking que no se rompen en móviles.
   Todos sus textos heredan el tema claro/oscuro; sin tarjetas blancas forzadas. */
.bi-mini-kpi-grid {
  display:grid; grid-template-columns:repeat(var(--bi-kpi-cols,3),minmax(0,1fr));
  gap:.62rem; margin:.25rem 0 .9rem;
}
.bi-mini-kpi {
  min-width:0; border-radius:11px;
  border:1px solid rgba(140,145,150,.2);
  padding:.72rem .85rem;
  background:rgba(128,137,146,.075);
}
.bi-mini-kpi-label {
  color:inherit; opacity:.75; font-size:.77rem; font-weight:600;
  overflow-wrap:break-word; line-height:1.32;
}
.bi-mini-kpi-value {
  font-size:1.45rem; font-weight:750; line-height:1.3;
  font-variant-numeric:tabular-nums; margin-top:.18rem;
}
.bi-rank-list {
  border:1px solid rgba(140,145,150,.2);
  border-radius:12px; overflow:hidden; margin:.1rem 0 .7rem;
}
.bi-rank-row {
  display:flex; align-items:center; gap:.7rem;
  padding:.68rem .75rem; min-width:0;
  border-bottom:1px solid rgba(140,145,150,.16);
}
.bi-rank-row:last-child {border-bottom:0;}
.bi-rank-num {font-size:.77rem; opacity:.55; min-width:1.5rem;}
.bi-rank-zone {
  min-width:0; flex:1 1 auto; line-height:1.3;
  font-size:.9rem; overflow-wrap:anywhere;
}
.bi-rank-value {
  flex:0 0 auto; min-width:2.3rem;
  border-radius:9px; padding:.28rem .45rem;
  text-align:center; font-variant-numeric:tabular-nums;
  background:rgba(128,137,146,.12);
}
@media(max-width:700px) {
  .bi-mini-kpi-grid {gap:.38rem; margin:.2rem 0 .75rem;}
  .bi-mini-kpi {padding:.58rem .55rem; border-radius:9px;}
  .bi-mini-kpi-label {font-size:.68rem; line-height:1.22;}
  .bi-mini-kpi-value {font-size:1.36rem;}
  .bi-rank-row {padding:.52rem .6rem; gap:.43rem;}
  .bi-rank-num {min-width:1.15rem;}
  .bi-rank-zone {font-size:.86rem;}
  .bi-rank-value {font-size:.94rem;}
  /* Sin barra de botones adicional: se conserva la navegación oficial de Streamlit. */
  /* Los gráficos deben mantenerse dentro del ancho disponible. */
  [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {
    min-width:0 !important; max-width:100%;
  }
}
"""

# sistema visual común; los fondos de tarjetas heredan el tema.
CSS += r"""
:root { --bi-vino:#862536; --bi-vino-profundo:#601B2A; }

.block-container {max-width:1280px !important; padding-inline:1.5rem !important;}
[data-testid="stVerticalBlock"] {gap:.75rem;}
[data-testid="stMarkdownContainer"] p {line-height:1.55;}
[data-testid="stHeading"] h1, .stMarkdown h1 {font-size:1.85rem; line-height:1.2; letter-spacing:-.02em; padding:.1rem 0 .25rem;}
[data-testid="stHeading"] h2, .stMarkdown h2 {font-size:1.55rem; line-height:1.25; padding:.1rem 0 .25rem;}
[data-testid="stHeading"] h3, .stMarkdown h3 {font-size:1.2rem; line-height:1.35; padding:.1rem 0 .2rem;}
[data-testid="stHeading"] h4, .stMarkdown h4 {font-size:1rem; line-height:1.35; padding:.1rem 0 .2rem;}
[data-testid="stCaptionContainer"] p {font-size:13px; line-height:1.45;}
[data-testid="stWidgetLabel"] p {font-size:14px; font-weight:550;}

[data-testid="stMetricLabel"] p {font-size:13px;}
[data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button {min-height:42px; font-weight:600;}
.bi-identity {min-height:0; padding:0 0 .25rem; gap:10px;}
.bi-emblem {background:#601B2A; font-size:22px; padding:8px 10px;}
.bi-brand {font-size:24px; line-height:1.25;}
.bi-claim {font-size:13px;}
.bi-hero, .bi-hero--landing {background:linear-gradient(112deg,#601B2A,#862536); color:#fff; padding:24px; margin:0; border-radius:14px;}
.bi-hero h1, .bi-hero--landing h1 {font-size:32px; line-height:1.18; color:#fff; padding:0; margin:8px 0;}
.bi-hero p, .bi-hero--landing p {font-size:15px; line-height:1.5; color:#fff; margin:0;}
.bi-kicker {font-size:12px; color:#F5E8EB; letter-spacing:.08em;}
.bi-blog-kicker {color:var(--st-primary-color,#862536);}
.bi-mini-kpi-grid {gap:10px; margin:0 0 6px;}
.bi-mini-kpi {background:var(--st-secondary-background-color,rgba(128,137,146,.075)); padding:12px; border-radius:10px;}
.bi-mini-kpi-label {font-size:13px; line-height:1.35; opacity:.85;}
.bi-mini-kpi-value {font-size:30px; color:var(--st-primary-color,#A94D61); font-weight:700;}
.bi-progress-label {display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; font-size:13px; margin-bottom:8px;}
.bi-progress-label strong {font-size:24px; color:var(--st-primary-color,#A94D61);}
.bi-progress {height:12px; border-radius:20px; background:rgba(151,111,122,.20); overflow:hidden;}
.bi-progress span {display:block; height:100%; background:#862536; border-radius:20px;}
[class*="st-key-bi_tarjeta_"] [data-testid="stButton"] button {text-align:left; min-height:42px;}
[class*="st-key-bi_tarjeta_"] [data-testid="stMarkdownContainer"] p {margin:0;}
.bi-card-icon {font-size:22px; line-height:1; color:var(--st-primary-color,#A94D61);}
.st-key-bi_panel_titulo {background:#601B2A; color:white; border-radius:12px; padding:14px 18px;}
.st-key-bi_panel_titulo p, .st-key-bi_panel_titulo h2 {color:white !important;}
@media (max-width: 700px) {

 .block-container {padding-inline:.8rem !important;}
 .bi-hero, .bi-hero--landing {padding:18px;}
 .bi-hero h1,.bi-hero--landing h1 {font-size:26px;}
 .bi-brand {font-size:21px;}
 .bi-mini-kpi-grid {grid-template-columns:repeat(2,minmax(0,1fr)); gap:7px;}
 .bi-mini-kpi {padding:9px;}
 .bi-mini-kpi-value {font-size:25px;}
 .bi-mini-kpi-label {font-size:12px;}
 [data-testid="stHorizontalBlock"] {row-gap:.6rem !important;}

}
"""

# encabezado nativo legible y métricas compactas en todas las rutas.
CSS += r"""
/* No se cambia la posición del encabezado ni se duplica la navegación.
   Una reserva superior mayor que la barra evita solapar el primer título. */
[data-testid="stMainBlockContainer"] {
  padding-top:4.75rem !important; padding-bottom:1.25rem !important;
}
[data-testid="stHeader"] {background:#601B2A; color:#fff;}
/* El texto de los enlaces es un descendiente del elemento nativo. El color
   de un enlace por sí solo no reemplaza el color explícito de sus párrafos. */
[data-testid="stHeader"] button,
[data-testid="stHeader"] a,
[data-testid="stHeader"] [role="button"],
[data-testid="stHeader"] [data-testid="stTopNavLink"],
[data-testid="stHeader"] [data-testid="stTopNavLink"] *,
[data-testid="stHeader"] button span,
[data-testid="stHeader"] a p,
[data-testid="stHeader"] a span,
[data-testid="stHeader"] button svg,
[data-testid="stHeader"] [data-testid="stExpandSidebarButton"] * {
  color:#fff !important;
}
[data-testid="stHeader"] button:hover,
[data-testid="stHeader"] a:hover {background-color:rgba(255,255,255,.15);}
[data-testid="stHeader"] a[aria-current="page"],
[data-testid="stHeader"] [data-testid="stTopNavLink"][aria-selected="true"] {
  background-color:rgba(255,255,255,.20); border-radius:7px;
}
[data-testid="stHeader"] a:focus-visible,
[data-testid="stHeader"] button:focus-visible {outline:2px solid white; outline-offset:2px;}
/* El menú móvil conserva su superficie y los colores del tema nativo. */
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {font-weight:600;}

/* Métricas nativas: el valor puede estar dentro de un div o un párrafo.
   Se dimensiona ese contenido, no solo el contenedor exterior. */
[data-testid="stMetric"] {
  min-width:0; min-height:0 !important; padding:.4rem .65rem !important;
  gap:.25rem !important; border-radius:10px; height:auto !important;
}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
  font-size:.88rem !important; line-height:1.35 !important;
  font-weight:550 !important; white-space:normal !important; margin:0 !important;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] div,
[data-testid="stMetricValue"] p, [data-testid="stMetricValue"] span {
  font-size:1.85rem !important; font-weight:700 !important;
  line-height:1.18 !important; font-variant-numeric:tabular-nums;
  margin:0 !important; padding:0 !important;
  white-space:normal !important; overflow-wrap:anywhere;
}
.bi-mini-kpi-grid {gap:.55rem; margin:.15rem 0 .45rem;}
.bi-mini-kpi {padding:.65rem .8rem; background:rgba(128,137,146,.045);}
.bi-mini-kpi-label {font-size:.88rem; line-height:1.35;}
.bi-mini-kpi-value {font-size:1.85rem; line-height:1.2; margin-top:.18rem; overflow-wrap:anywhere;}
.bi-hero--landing {padding:24px; margin-bottom:.4rem;}
.bi-identity {margin-bottom:.35rem;}
.bi-progress {height:9px;}
@media (max-width:700px) {
  [data-testid="stMainBlockContainer"] {padding-top:4.5rem !important;}
  [data-testid="stHeading"] h1, .stMarkdown h1 {font-size:1.6rem;}
  [data-testid="stHeading"] h2, .stMarkdown h2 {font-size:1.4rem;}
  .bi-hero--landing {padding:18px;}
  [data-testid="stMetricValue"], [data-testid="stMetricValue"] div,
  [data-testid="stMetricValue"] p, [data-testid="stMetricValue"] span {font-size:1.65rem !important;}
  .bi-mini-kpi-grid {grid-template-columns:repeat(2,minmax(0,1fr));}
  .bi-mini-kpi {padding:.55rem .6rem;}
  .bi-mini-kpi-value {font-size:1.65rem;}
  .bi-mini-kpi-label {font-size:.83rem;}
  .bi-mini-kpi-grid > .bi-mini-kpi:last-child:nth-child(odd) {grid-column:1/-1;}
}
"""

# solo tarjetas del centro de gestión, sin alterar otros módulos.
CSS += r"""
[class*="st-key-bi_tarjeta_"] [data-testid="stButton"] button {
  min-height:44px; padding:.45rem .8rem; text-align:center;
  font-weight:600; white-space:nowrap;
}
[class*="st-key-bi_tarjeta_"] [data-testid="stButton"] button p {
  font-size:.88rem; line-height:1.25; margin:0;
}
[class*="st-key-bi_modulo_texto_"] {
  min-width:0; max-width:100%;
}
[class*="st-key-bi_modulo_texto_"] [data-testid="stMarkdownContainer"] p {
  font-size:1rem; line-height:1.3; overflow-wrap:break-word;
}
[class*="st-key-bi_modulo_texto_"] [data-testid="stCaptionContainer"] p {
  font-size:.83rem; line-height:1.35; margin:0;
}
/* En pantallas estrechas, el flex nativo permite salto de fila si hace falta.
   No forzamos desplazamiento horizontal ni un botón de ancho completo. */
@media (max-width:700px) {
  [class*="st-key-bi_tarjeta_"] [data-testid="stButton"] button {
    padding:.4rem .65rem;
  }
  [class*="st-key-bi_modulo_texto_"] {
    max-width:100%;
  }
}
"""

# Identidad visual de los cuatro módulos técnicos. Se conservan los estilos públicos,
# los controles nativos, la navegación y la configuración de tema de Streamlit.
CSS += r"""
.clc-modulo-cabecera {
  background: #601B2A; color: #fff; border-radius: 12px;
  padding: 16px 20px; margin: 0 0 .3rem;
}
.clc-modulo-cabecera h2 {
  color: #fff !important; font-size: 1.55rem !important;
  line-height: 1.25; margin: .25rem 0 !important; padding: 0 !important;
}
.clc-modulo-cabecera p {
  color: #F5E8EB !important; font-size: .9rem;
  margin: 0 !important; line-height: 1.4;
}
.clc-modulo-entorno {font-size: .76rem; color: #F5E8EB; line-height: 1.4;}
.clc-kpi-grid {
  grid-template-columns: repeat(var(--bi-kpi-cols,3),minmax(0,1fr));
  gap: .55rem; margin: .15rem 0 .55rem;
}
.clc-kpi-grid .bi-mini-kpi {
  min-width: 0; padding: .72rem .85rem; border-radius: 10px;
  display:flex; flex-direction:column; justify-content:space-between; gap:.2rem;
  background: var(--st-secondary-background-color, rgba(128,137,146,.055));
  border: 1px solid rgba(140,145,150,.18);
}
.clc-kpi-grid .bi-mini-kpi-label {font-size: .84rem; font-weight: 550; opacity: .84; line-height: 1.35;}
.clc-kpi-grid .bi-mini-kpi-value {
  font-size: 1.45rem; font-weight: 700; line-height: 1.25;
  color: var(--st-primary-color, #A94D61); overflow-wrap: anywhere;
}
/* Se destaca la primera recomendación sin cambiar sus datos ni su clasificación. */
.st-key-clc_primera_atencion [data-testid="stVerticalBlockBorderWrapper"] {
  border-radius: 10px;
}
.st-key-clc_primera_atencion {border-left: 4px solid var(--st-primary-color,#862536); border-radius: 10px;}
/* Radio de contexto: siguen siendo opciones nativas, con acceso por teclado. */
.st-key-clc_radio_contexto [role="radiogroup"] {display:flex; gap:.5rem; width:100%;}
.st-key-clc_radio_contexto [role="radiogroup"] > label {
  flex: 1 1 0; min-width: 0; margin: 0; padding: .55rem .65rem;
  border: 1px solid rgba(140,145,150,.3); border-radius: 9px;
  background: var(--st-secondary-background-color, transparent);
  justify-content: center;
}
.st-key-clc_radio_contexto [role="radiogroup"] > label:has(input:checked) {
  background: #702437; color: #fff; border-color: #702437;
}
.st-key-clc_radio_contexto [role="radiogroup"] > label:has(input:checked) p {color:#fff !important;}
.st-key-clc_radio_contexto [role="radiogroup"] > label:focus-within {outline:2px solid #A94D61; outline-offset:2px;}
/* Uniformidad de los contenedores nativos solo dentro de una vista técnica. */
[data-testid="stMainBlockContainer"]:has(.clc-modulo-cabecera) [data-testid="stExpander"] details,
[data-testid="stMainBlockContainer"]:has(.clc-modulo-cabecera) [data-testid="stDataFrame"] {
  border-radius: 10px;
}
[data-testid="stMainBlockContainer"]:has(.clc-modulo-cabecera) [data-testid="stExpander"] summary {min-height: 42px;}
@media (max-width:700px) {
  .clc-modulo-cabecera {padding: 13px 14px;}
  .clc-modulo-cabecera h2 {font-size: 1.35rem !important;}
  .clc-kpi-grid {grid-template-columns:repeat(min(var(--bi-kpi-cols,3),2),minmax(0,1fr));gap:.42rem;}
  .clc-kpi-grid--breve {grid-template-columns:repeat(var(--bi-kpi-cols,3),minmax(0,1fr));}
  .clc-kpi-grid .bi-mini-kpi {padding:.55rem .55rem;}
  .clc-kpi-grid .bi-mini-kpi-label {font-size:.76rem;}
  .clc-kpi-grid .bi-mini-kpi-value {font-size:1.25rem;}
  .clc-kpi-grid--breve > .bi-mini-kpi:last-child:nth-child(odd) {grid-column:auto;}
}
"""
