# 视觉设计简报 + AI 出图提示词(桌面陪伴机器人)

> 日期:2026-08-30 · 用途:给工业设计师 / AI 出图工具执行的美术方向。**不是技术 spec**(技术在 docs/superpowers/specs/)。
> 参考基准:HERMIT 那款宠物机器人的产品级 ID 渲染(圆润鹅卵石 + 亮黑面罩 + 暖光眼 + 可变形 + 角色化)。
> ⚠️老实说:这份文档是"通往美"的**输入**——真正的产品级渲染来自 3D 建模(Blender)/ 设计师 / AI 出图,
> 不来自代码堆几何体。有了漂亮 mesh 后,再由仿真(Three.js 加载 GLTF)接四通道驱动它。

---

## A. 设计简报 / 美术方向

### A0 灵魂(与形无关的锚,先定这个)
它是**读经/默想时安静待在你身边的温暖存在**——不是冷科技、不是廉价玩具、不是攻击性机器。
情绪基调:**温暖、温柔、平静、可信、有陪伴感**,偶尔俏皮但克制。
关键词:warm / gentle / calm / trustworthy / soft / quiet companion / unobtrusive。
**形象不锁死物种**(不必是羊);什么造型最耐看、最有陪伴感就用什么。灵魂不变,身体开放。

### A1 设计语言(学 HERMIT,但调成"暖")
- **轮廓**:圆润、无硬边、可握可抱的**鹅卵石/团子**感。饱满、亲和。
- **脸 = 一整块微弧的深色亮面罩,里面两只暖光眼**(圆润豆形)。**情绪靠眼形/眼神/微动**,不靠繁复五官。
  可选一个极简暖光"腮点/小嘴"。→ 比"方屏嵌方脑袋"高级得多,也更容易做好看。
- **材质对比(高级感来源)**:哑光柔壳(奶白/暖白/羊毛感)+ **亮面深色面罩** + 极少量暖铜/金点缀。
- **姿态会说话**:略前倾=专注、缩起=安睡、微抬=好奇——即我们的"动作"通道,造型上要能体现。
- **摆放**:插电静置(见 A4),桌上直接坐(要有平/配重的底,能稳坐)。**可选**一个极简底座**只为藏线 + 定坐姿**,
  **不是充电座**——我们不需要充电(无电池)。
- **尺度**:小、桌面、想放桌角/手边的亲密尺度。

### A2 配色(暖,避开 HERMIT 的冷冰蓝)
起点(可调):主壳 暖白/燕麦 `#F2ECE0` 哑光;面罩 近黑暖调 `#14110E` 亮面;
眼光 暖白 `#FFE9C7` 发光;点缀 暖铜/金 `#C9A66B`(极少量)。
理由:我们是**温暖的读经陪伴**,冷科技蓝不符调性。

### A3 形态方向(开放,交 AI 出图探索,挑最耐看的一版)
1. **纯团子/鹅卵石**:暖白圆团 + 深色面罩眼。最简、最好做、最百搭(推荐先探这版)。
2. **团子 + 极简耳朵/小披风轮廓**:暗示温柔/守护感,但**不写实成某种动物**。
3. **抽象小生物**:可收的短肢/小尾,像 HERMIT 那样能"缩成蛋"(可变形,后期成本高,先看概念)。

### A4 工程可落地(让"美"是能造的,别脱离硬件)
- **供电=插电静置(USB-C 墙插),无电池、无充电座、不自主移动**——这是我们和 HERMIT / Reachy 无线版
  (带电池/会动/要充电坞)的**有意分野**(省成本、简单)。所以形态**无需**为轮子/腿/电池/坞让路,
  就是个"坐在那儿会表情的团子";只需一根电源线(可选底座藏线)。
- 面罩后面要能放"脸"(OLED/LCD 或发光眼阵列)+ 可选相机。
- 机身要容得下 Pi(85.6×56.5mm)、喇叭、麦 → 团子不能太小(仿真已知下限)。
- **概念阶段形先行,工程后配**:形定了回仿真做等比 fit + 机械排布调和。

### A5 角色 / 场景(像 HERMIT 的生活图,既是品牌调性也是四通道行为的视觉目标)
桌角安静陪着;读经时"看着你、专注前倾";念到经文轻轻点头;夜里窝进巢里睡;偶尔投一个暖心小表情。

---

## B. AI 出图提示词(拿去 Midjourney / 即梦 / 可灵 等生成概念图)

用法:先跑「基底 + 形态方向 1」出一批,挑轮廓+脸最暖最耐看的;锁定"深色面罩+暖光眼"这张脸不变;
再用角色表 prompt 出多视角;最后用场景 prompt 出生活图。生图工具我这边没有,提示词我写到位,你来跑。

**基底风格(所有 prompt 都带)**
```
product design render, industrial design concept, soft studio lighting, seamless off-white background,
matte soft-touch shell, glossy dark visor face with two warm glowing eyes, rounded pebble silhouette,
premium minimal, warm ivory and oatmeal palette, subtle brass accent, gentle calm friendly companion,
cozy warm trustworthy, cute but not childish, soft cinematic shadows, octane/keyshot render, high detail
```
**避免(negative)**
```
cold blue tech look, sharp edges, busy panel lines, humanoid face, exposed screen bezel, text, logo, cluttered
```

**① 纯团子 hero(先探这版)**
```
[基底], a small rounded pebble companion robot, no limbs, plump friendly body, one continuous glossy
dark curved visor with two soft warm glowing eyes, tiny brass dot accent, 3/4 hero view, sitting on a
clean surface, warm inviting --ar 3:4
```
**② 团子 + 极简耳朵/披风轮廓**
```
[基底], rounded companion robot with soft subtle ear-like or hood-like silhouette (not a literal animal),
gentle guardian feeling, glossy dark visor face + warm glowing eyes, 3/4 hero view --ar 3:4
```
**③ 抽象小生物(可变形/缩成蛋)**
```
[基底], small soft creature robot with tuckable short limbs, can curl into a smooth egg/pebble,
two poses: deployed exploring pose and curled sleeping pebble, glossy dark visor + warm eyes --ar 3:4
```
**④ 休息/睡眠姿(插电静置,无充电坞)**
```
[基底], the rounded companion robot sitting directly on a desk, eyes dimmed to sleep, a single thin power
cable running out the back, optional minimal low base just hiding the cable (not a charging dock),
cozy evening light --ar 3:4
```
**⑤ 角色表(锁定造型后,出多视角给建模用)**
```
[基底], character turnaround sheet, same design consistent, front view / side view / 3-4 view / back view,
neutral pose, clean layout --ar 16:9
```
**⑥ 生活场景(品牌调性 / 行为视觉)**
```
[基底 但改暖夜光], the companion robot on a wooden desk beside an open book, warm evening lamp light,
cozy home, quietly attentive, cinematic --ar 3:4
```

---

## 下一步(选出满意概念图后)
挑定一版 → 3D 建模(Blender / 找人 / 从概念图建)→ 导出 GLTF → 我把它加载进仿真、接四通道驱动 →
再回工程做等比 fit 与机械排布。**这份简报 + 提示词就是这条链的起点。**
