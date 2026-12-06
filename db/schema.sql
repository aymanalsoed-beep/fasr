-- فسر · مخطط قاعدة البيانات (PostgreSQL 15+ / Supabase) · مسودة 1
--
-- المعرّفات مشتركة مع أسرة المواقع (مرقوم، لقط، القراءات):
--   السورة 78 · الآية '78:9' · الكلمة '78:9:3' · الجذر 'س-ب-ت' (حروف بينها شَرطة، والمضعّف مفكوك)
-- فلو دُمجت المواقع لاحقًا التقت الجداول دون تحويل.
--
-- الفكرة المحورية: كل معلومة «نقل» له مصدر وموضع، يُدخل مرة واحدة ويظهر في كل صفحة يتصل بها.
-- لا يظهر للزوار إلا ما حالته 'published'.
--
-- جداول الإعراب التفصيلية (الأوجه، الجمل، القائمة المغلقة للوظائف) يعدّها مسار الإعراب،
-- وتُضاف هنا في ملف مستقل: db/irab.sql.

create type review_status as enum ('draft', 'reviewed', 'published');
create type naql_voice as enum ('own', 'reported', 'refuted');   -- قول المؤلف، أو حكاية عن غيره، أو رد

-- ───────── النص القرآني ─────────
create table surah (
  n smallint primary key,
  name text not null,
  kind text not null check (kind in ('مكية', 'مدنية')),
  ayat smallint not null
);

create table ayah (
  id text primary key,                         -- '78:9'
  surah smallint not null references surah(n),
  n smallint not null,
  text_uthmani text not null,
  text_plain text not null,                    -- إملائي بلا تشكيل، للبحث
  unique (surah, n)
);

create table root (
  id text primary key,                         -- 'س-ب-ت'
  letters text[] not null,
  core_meaning text,                           -- المعنى الأصلي بصياغة فسر (على طريقة المقاييس)
  core_meaning_source text                     -- الكتاب الذي بُنيت عليه الصياغة
);

create table word (
  id text primary key,                         -- '78:9:3'
  ayah_id text not null references ayah(id),
  pos smallint not null,                       -- ترتيب الكلمة في الآية
  text_uthmani text not null,
  text_plain text not null,
  root_id text references root(id),
  lemma text,
  part text check (part in ('N', 'V', 'P')),   -- اسم، فعل، حرف
  wazn text,
  sarf text,                                   -- الوصف الصرفي بالعربية (من المدونة القرآنية، يُراجع)
  morphology jsonb,                            -- المقاطع والسمات كما في المدونة
  unique (ayah_id, pos)
);
create index on word (root_id);
create index on word (text_plain);

-- ───────── المصادر والأعلام ─────────
create table alam (                            -- الأعلام: شعراء، لغويون، مفسرون، قراء، نحاة
  id text primary key,                         -- 'ibn_qutayba'
  name text not null,
  kunya text,
  death_ah smallint,                           -- فارغ = حي أو مجهول الوفاة، لا يُخمَّن
  tabaqa text,
  roles text[] not null default '{}'           -- {شاعر,لغوي,مفسر,قارئ,نحوي}
);

create table book (
  id text primary key,                         -- 'ibn_qutayba_gharib'
  title text not null,
  author_id text references alam(id),
  author_name text not null,
  death_ah smallint,
  kind text not null,                          -- gharib | maani | lexicon | tafsir | irab | qiraat | balagha | furuq | wujuh
  arrangement text check (arrangement in ('surah', 'alpha', 'root')),
  edition text,                                -- الطبعة المعتمدة
  editor text,                                 -- المحقق
  is_core_gharib boolean not null default false,  -- يدخل في حساب درجة الغرابة
  rights text not null default 'heritage',     -- heritage | protected | licensed
  visible boolean not null default true,       -- مفتاح الإخفاء بضغطة واحدة
  external_ref jsonb                           -- {"khizana_book_id": 23630, "shamela": …}
);

-- ───────── النقل: الجسر بين الكتاب وكل ما في الموقع ─────────
create table naql (
  id bigserial primary key,
  book_id text not null references book(id),
  volume smallint,
  page_from int,
  page_to int,
  page_label text,                             -- 'ج2/ص312' كما يُعرض
  text text not null,                          -- متن المؤلف فقط، بلا حواشي المحقق
  kind text not null,                          -- معنى | إعراب | صرف | بلاغة | قراءة | تفسير | فرق | معجم
  voice naql_voice not null default 'own',
  speaker text,                                -- إن كان يحكي قول غيره: 'ابن عباس'
  note text,                                   -- تعليق المحرر
  verified_at date,                            -- تاريخ المطابقة الحرفية مع المطبوع
  verify_result text,                          -- مطابق | غير مطابق
  status review_status not null default 'draft',
  reviewer text,
  created_at timestamptz not null default now()
);

-- بماذا يتصل النقل (يمكن أن يتصل بأكثر من شيء)
create table naql_link (
  naql_id bigint not null references naql(id) on delete cascade,
  word_id text references word(id),
  ayah_id text references ayah(id),
  root_id text references root(id),
  gharib_id text,                              -- references gharib(id)، يضاف بعد إنشائه
  shahid_id bigint,                            -- references shahid(id)
  masala_id text,                              -- references masala(id)
  check (num_nonnulls(word_id, ayah_id, root_id, gharib_id, shahid_id, masala_id) >= 1)
);
create index on naql_link (word_id);
create index on naql_link (ayah_id);
create index on naql_link (root_id);
create index on naql_link (gharib_id);

-- ───────── الغريب ─────────
create table gharib (
  id text primary key,                         -- 'sijjil'
  lafz text not null,                          -- اللفظ كما في المصحف
  root_id text references root(id),
  meaning text,                                -- المعنى المختار بصياغة فسر في سطر
  degree smallint not null default 0,          -- عدد الكتب الأساسية التي فسّرته (يحسب من النقول)
  by_usage boolean not null default false,     -- «غريب بالاستعمال»: يخالف معناه المعاصر
  note text,
  status review_status not null default 'draft'
);
create table gharib_location (                 -- المواضع التي ينطبق عليها المدخل
  gharib_id text not null references gharib(id) on delete cascade,
  word_id text not null references word(id),
  primary key (gharib_id, word_id)
);
alter table naql_link add foreign key (gharib_id) references gharib(id);

-- ───────── المعاجم ─────────
create table root_alias (                      -- كل رسم لعنوان مادة يُردّ إلى الجذر المعياري
  alias text not null,                         -- 'ثج'، 'وَهَجَ'
  book_id text references book(id),            -- فارغ = يسري على كل المعاجم
  root_id text not null references root(id),
  reason text,                                 -- مضعف | تشكيل | إبدال علة | همز
  unique (alias, book_id)
);
create table lexicon_entry (                   -- المادة كاملة؛ ما يظهر في الصفحة نقول مرتبطة بها
  id bigserial primary key,
  root_id text not null references root(id),
  book_id text not null references book(id),
  heading_raw text,
  volume smallint, page_from int, page_to int,
  full_text text,
  found_by text default 'index'                -- index | text_search | manual
);

-- ───────── الشواهد ─────────
create table shahid (
  id bigserial primary key,
  text text not null,                          -- البيت مشكولًا
  part_cited text,                             -- الشطر المستشهد به
  poet_id text references alam(id),
  poet_name text,
  attribution_note text,                       -- مجهول القائل، أو مختلف في نسبته
  bahr text,                                   -- البحر
  qafiya text,
  era text,                                    -- جاهلي | مخضرم | إسلامي | أموي | عباسي
  poem text,
  status review_status not null default 'draft'
);
alter table naql_link add foreign key (shahid_id) references shahid(id);

-- ───────── القراءات (مختصر إلى أن يُطلق موقع القراءات) ─────────
create table qiraa (
  id bigserial primary key,
  word_id text not null references word(id),
  reading text not null,                       -- الوجه المقروء
  readers text[] not null,                     -- القراء أو الرواة
  mutawatira boolean not null,
  effect text,                                 -- أثرها في المعنى
  status review_status not null default 'draft'
);

-- ───────── المسائل والمتون والبحوث ─────────
create table masala (
  id text primary key,                         -- 'iltifat'
  title text not null,
  field text not null,                         -- نحو | صرف | بلاغة | فروق | وجوه ونظائر
  body text,
  status review_status not null default 'draft'
);
create table masala_example (
  masala_id text not null references masala(id) on delete cascade,
  word_id text references word(id),
  ayah_id text references ayah(id)
);
alter table naql_link add foreign key (masala_id) references masala(id);

create table matn_bayt (
  matn text not null,                          -- 'alfiyya'
  n int not null,
  text text not null,
  bab text,
  primary key (matn, n)
);
create table matn_example (
  matn text not null, n int not null,
  ayah_id text references ayah(id),
  masala_id text references masala(id),
  foreign key (matn, n) references matn_bayt(matn, n)
);

create table bahth (                           -- الرسائل والبحوث
  id bigserial primary key,
  title text not null,
  researcher text not null,
  kind text,                                   -- رسالة | بحث محكم | كتاب
  institution text,
  year int,
  url text,
  root_ids text[] default '{}',
  masala_ids text[] default '{}'
);

-- ───────── الصلاحيات: القراءة العامة للمنشور فقط، والكتابة للمحررين ─────────
alter table naql enable row level security;
create policy "عام: المنشور فقط" on naql for select using (status = 'published');
alter table gharib enable row level security;
create policy "عام: المنشور فقط" on gharib for select using (status = 'published');
alter table shahid enable row level security;
create policy "عام: المنشور فقط" on shahid for select using (status = 'published');
-- سياسات المحررين (insert/update) تضاف حين تُبنى لوحة التحرير، مربوطة بجدول editors في Supabase Auth.
