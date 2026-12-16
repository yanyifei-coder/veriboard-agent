
const SPEC = {"project": {"friendlyName": "555呼吸灯板_TypeC充电_热身练习", "name": "breathing-555-led", "description": "锂电池供电555呼吸灯板，Type-C充电（TC-01 基线案例）"}, "board": {"width_mm": 45, "height_mm": 35}, "components": [{"designator": "J1", "libName": "KH-TYPE-C-FS.L10-6P", "symbolUuid": "e5e3af61e0564e2f9bb2e6f6d4ea891e", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 200, "y": 400}, {"designator": "R1", "libName": "RC0805FR-075K11L", "symbolUuid": "0de1e6c8ca2e4651a10d4e674a363cd8", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 60, "y": 300, "note": "CC1 下拉 5.11k"}, {"designator": "R2", "libName": "RC0805FR-075K11L", "symbolUuid": "0de1e6c8ca2e4651a10d4e674a363cd8", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 60, "y": 330, "note": "CC2 下拉 5.11k"}, {"designator": "C1", "libName": "C0805X5R106K160NT", "symbolUuid": "0d726ceef934487584b6182c7a4d60a6", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 400, "y": 300, "note": "VBUS 输入滤波 10uF"}, {"designator": "C2", "libName": "C0805X5R106K160NT", "symbolUuid": "0d726ceef934487584b6182c7a4d60a6", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 900, "y": 300, "note": "BAT 滤波 10uF"}, {"designator": "C3", "libName": "CL21B104KBCNNNC", "symbolUuid": "c87b1e9db09f46928c872bf5f58a142d", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1500, "y": 480, "note": "555 退耦 100nF"}, {"designator": "C4", "libName": "C0805X7R103J500NT", "symbolUuid": "e7190468e2724820a4416318a1b7b6eb", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1450, "y": 700, "note": "振荡定时 10nF"}, {"designator": "C5", "libName": "C0805X5R106K160NT", "symbolUuid": "0d726ceef934487584b6182c7a4d60a6", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1200, "y": 600, "note": "呼吸调制滤波 10uF"}, {"designator": "R3", "libName": "RC0805FR-072K4L", "symbolUuid": "10c251da6a83466e92e3843c42fe1fbe", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 560, "y": 400, "note": "PROG 充电电流 500mA"}, {"designator": "R4", "libName": "RC0805FR-071KL", "symbolUuid": "eec94bf122e641b4b6c645e67f5cb84d", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 820, "y": 450, "note": "CHRG# 指示限流"}, {"designator": "R5", "libName": "RC0805FR-071KL", "symbolUuid": "eec94bf122e641b4b6c645e67f5cb84d", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 820, "y": 560, "note": "STDBY# 指示限流"}, {"designator": "R6", "libName": "RC0805FR-0710KL", "symbolUuid": "bde0031a9d3647d6bf62cf0c9d89e992", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1650, "y": 560, "note": "振荡 Ra 10k"}, {"designator": "R7", "libName": "RC0805FR-0747KL", "symbolUuid": "061826d8a6584262992a5673f365e6d6", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1650, "y": 640, "note": "振荡 Rb 47k"}, {"designator": "R8", "libName": "RC0805FR-07470KL", "symbolUuid": "3b003475a45f40efb95ed49097b37308", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1250, "y": 560, "note": "呼吸调制 470k"}, {"designator": "R9", "libName": "RC0805FR-07470RL", "symbolUuid": "1408921245734e40a068f2638bc47262", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1430, "y": 820}, {"designator": "R10", "libName": "RC0805FR-07470RL", "symbolUuid": "1408921245734e40a068f2638bc47262", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1590, "y": 820}, {"designator": "R11", "libName": "RC0805FR-07470RL", "symbolUuid": "1408921245734e40a068f2638bc47262", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1750, "y": 820}, {"designator": "R12", "libName": "RC0805FR-07470RL", "symbolUuid": "1408921245734e40a068f2638bc47262", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1910, "y": 820}, {"designator": "LED1", "libName": "LED0805", "symbolUuid": "db6786549b0c470e82b3da969caecb94", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 880, "y": 450, "note": "充电指示 红"}, {"designator": "LED2", "libName": "LED0805-G", "symbolUuid": "b8564f60696d40ef8a94801e16f8cba6", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 880, "y": 560, "note": "充满指示 绿"}, {"designator": "LED3", "libName": "LED0805", "symbolUuid": "db6786549b0c470e82b3da969caecb94", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1350, "y": 820}, {"designator": "LED4", "libName": "LED0805", "symbolUuid": "db6786549b0c470e82b3da969caecb94", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1510, "y": 820}, {"designator": "LED5", "libName": "LED0805-G", "symbolUuid": "b8564f60696d40ef8a94801e16f8cba6", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1670, "y": 820}, {"designator": "LED6", "libName": "LED0805-G", "symbolUuid": "b8564f60696d40ef8a94801e16f8cba6", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1830, "y": 820}, {"designator": "U1", "libName": "TP4056_C382139", "symbolUuid": "614b4aa65162486184b619adbd3d8e53", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 700, "y": 400}, {"designator": "U2", "libName": "DW01A", "symbolUuid": "e20cbd4523e54979a9e87b2c375852d8", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 600, "y": 800, "note": "实际解析变体 DW01A_C2927799，引脚以 probe 为准"}, {"designator": "U3", "libName": "FS8205A", "symbolUuid": "596bbfca5879409b85afeb72c4832bc0", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 800, "y": 900, "note": "实际解析变体 FS8205A_C2830320"}, {"designator": "U4", "libName": "TLC555ID", "symbolUuid": "62e5731315134375834cd6f792e00c52", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1500, "y": 600}, {"designator": "B1", "libName": "PH2.0-2P", "symbolUuid": "f14833f3db1e44db8df08d95858f5792", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 250, "y": 800, "note": "实际解析变体 PH2.0-2P_C9900095162"}, {"designator": "D1", "libName": "1N4148W", "symbolUuid": "4b819f5baad84ba691f95e19be9d1555", "libraryUuid": "0819f05c4eef4c71ace90d822a990e87", "x": 1320, "y": 560, "note": "呼吸调制二极管"}], "nets": [{"name": "GND", "members": ["J1-2", "J1-1", "J1-A12", "J1-B12", "R1-1", "R2-1", "C1-2", "C2-2", "C3-2", "C4-2", "C5-2", "R3-1", "LED5-1", "LED6-1", "U1-1", "U1-3", "U1-9", "U4-1", "LED3-1", "LED4-1", "U3-2", "U3-5"]}, {"name": "VBUS", "members": ["J1-A9", "J1-B9", "C1-1", "LED1-2", "LED2-2", "U1-4", "U1-8"]}, {"name": "CC1", "members": ["J1-A5", "R1-2"]}, {"name": "CC2", "members": ["J1-B5", "R2-2"]}, {"name": "BAT", "members": ["U2-5", "C2-1", "C3-1", "R6-1", "U1-5", "U4-4", "U4-8", "B1-1"]}, {"name": "BM", "members": ["U2-2", "U2-6", "U3-1", "U3-3", "B1-2"]}, {"name": "NG1", "members": ["U2-1", "U3-6"]}, {"name": "NG2", "members": ["U2-3", "U3-4"]}, {"name": "OSC", "members": ["C4-1", "R7-1", "U4-2", "U4-6"]}, {"name": "RC", "members": ["U4-5", "C5-1", "R8-1"]}, {"name": "ND1", "members": ["R8-2", "D1-1"]}, {"name": "OUT", "members": ["R9-2", "R10-2", "R11-2", "R12-2", "U4-3", "D1-2"]}, {"name": "N2", "members": ["R10-1", "LED4-2"]}, {"name": "N3", "members": ["R11-1", "LED5-2"]}, {"name": "N4", "members": ["R12-1", "LED6-2"]}, {"name": "$1N97", "members": ["R3-2", "U1-2"]}, {"name": "$1N103", "members": ["R4-1", "U1-7"]}, {"name": "$1N104", "members": ["R4-2", "LED1-1"]}, {"name": "$1N106", "members": ["R5-1", "U1-6"]}, {"name": "$1N107", "members": ["R5-2", "LED2-1"]}, {"name": "$1N127", "members": ["R6-2", "R7-2", "U4-7"]}, {"name": "$1N136", "members": ["R9-1", "LED3-2"]}]};
const out = { placed: [], errors: [], projectId: null, schematicName: null, pageName: null, path: null };

// 1) 建工程（eprj3）
const projectId = await eda.dmt_Project.createProject(
    SPEC.project.friendlyName,
    SPEC.project.name || undefined,
    undefined, undefined,
    SPEC.project.description || undefined,
    undefined, 'eprj3');
if (!projectId) { return { ok: false, error: { code: 'CREATE_FAILED', message: 'createProject 未返回 uuid' } }; }
out.projectId = projectId;
if (!(await eda.dmt_Project.waitForReady())) out.errors.push('waitForReady(timeout) after create');
let cur = await eda.dmt_Project.getCurrentProjectInfo();
if (!cur || cur.uuid !== projectId) {
    const opened = await eda.dmt_Project.openProject(projectId);
    if (!(await eda.dmt_Project.waitForReady())) out.errors.push('waitForReady(timeout) after open');
    cur = await eda.dmt_Project.getCurrentProjectInfo();
}
out.path = cur && cur.path ? cur.path : null;

// 2) 使用自动创建的原理图（4.1.128 createProject 自带 Board1+Schematic1_1+P1）
const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
const sch = (schs || []).find(s => s.parentBoardName !== undefined && s.parentBoardName !== null) || (schs || [])[0];
if (!sch) return { ok: false, error: { code: 'NO_SCHEMATIC', message: '工程内无原理图' } };
out.schematicName = sch.name;
const page = (sch.page || [])[0];
out.pageName = page ? page.name : null;
const ID = { projectId: projectId, schematicName: sch.name, pageName: out.pageName };

// 3) 放置元件
const lib = SPEC.libraryUuid || '0819f05c4eef4c71ace90d822a990e87';
for (const c of SPEC.components) {
    const r = await eda.sch_SourcePrimitiveComponent.add({
        projectId: ID.projectId, schematicName: ID.schematicName, pageName: ID.pageName,
        libraryUuid: c.libraryUuid || lib, name: c.libName, x: c.x, y: c.y, designator: c.designator
    });
    if (!r.ok) out.errors.push('place ' + c.designator + ': ' + r.error.code);
    else out.placed.push(c.designator);
}

// 4) 引脚网络映射（designator-pinNumber -> net）
const pinNet = {};
for (const n of SPEC.nets) for (const m of n.members) pinNet[m] = n.name;

// 5) 逐元件取绝对引脚几何，生成短桩线 + 网络名（画布按名合并网络）
const comps = await eda.sch_PrimitiveComponent.getAll();
const pidOf = {};
for (const c of comps) { try { pidOf[c.getState_Designator()] = c.getState_PrimitiveId(); } catch (e) {} }
for (const c of SPEC.components) {
    const pid = pidOf[c.designator];
    if (!pid) { out.errors.push('no primitiveId for ' + c.designator); continue; }
    const g = await eda.sch_SourcePin.getGeometry(Object.assign({}, ID, { primitiveId: pid }));
    if (!g.ok) { out.errors.push('pins ' + c.designator + ': ' + g.error.code); continue; }
    for (const p of g.value || []) {
        const key = c.designator + '-' + p.pinNumber;
        const net = pinNet[key];
        if (!net) continue; // NC 引脚悬空
        let dx = 0, dy = 0;
        if (p.side === 'left') dx = -30; else if (p.side === 'right') dx = 30;
        else if (p.side === 'top') dy = 30; else dy = -30;
        const w = await eda.sch_PrimitiveWire.create([p.x, p.y, p.x + dx, p.y + dy], net);
        if (!w) out.errors.push('stub ' + key + ': create null');
    }
}

// 6) 双屏障（磁盘 + 画布）
const persist = await eda.sch_SourceDocument.waitForPersistReady({ projectId: projectId });
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
out.persist = persist && persist.ok === false ? JSON.stringify(persist.error) : 'ok';
out.consistent = consistent && consistent.ok === false ? JSON.stringify(consistent.error) : 'ok';
return { ok: true, value: out };
