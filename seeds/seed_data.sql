-- ============================================================
-- 派遣系统种子数据
-- ============================================================

-- 机种主数据
INSERT INTO models (id, model_code, model_name, english_name, model_type, product_type, primary_alert_rules) VALUES
    ('m0000000-0000-0000-0000-000000000001', 'X3354', 'X3354', 'Goodwell', 'MP', 'IPHONE', NULL),
    ('m0000000-0000-0000-0000-000000000002', 'X3554', 'X3554', 'Olympia', 'MP', 'IPHONE', NULL),
    ('m0000000-0000-0000-0000-000000000003', 'X5107', 'X5107', 'Ramen', 'MP', 'PAD', NULL);

-- 区域
INSERT INTO areas (id, code, name, factory, area_type, day_sdu_id, night_sdu_id) VALUES
    ('a0000000-0000-0000-0000-000000000001', 'FACT1-1F', '一厂一楼', '一厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000002', 'FACT1-2F', '一厂二楼', '一厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000003', 'FACT2-1F', '二厂一楼', '二厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000004', 'FACT2-2F', '二厂二楼', '二厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000005', 'FACT2-MEZ', '二厂夹层', '二厂', 'warehouse', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000006', 'FACT3-1F', '三厂一楼', '三厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000007', 'FACT3-2F', '三厂二楼', '三厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000008', 'FACT3-3F', '三厂三楼', '三厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000009', 'FACT4-1F', '四厂一楼', '四厂', 'production', NULL, NULL),
    ('a0000000-0000-0000-0000-000000000010', 'FACT4-2F', '四厂二楼', '四厂', 'production', NULL, NULL);

-- 站别主数据（独立于线体）
INSERT INTO stations (id, station_code, station_name, terminal_ip) VALUES
    ('s0000000-0000-0000-0000-000000000001', 'IR',  'IR',  NULL),
    ('s0000000-0000-0000-0000-000000000002', 'FDR', 'FDR', NULL),
    ('s0000000-0000-0000-0000-000000000003', 'WUP', 'WUP', NULL),
    ('s0000000-0000-0000-0000-000000000004', 'FT',  'FT',  NULL);

-- 机种-站别关联
INSERT INTO model_stations (model_id, station_id) VALUES
    ('m0000000-0000-0000-0000-000000000001', 's0000000-0000-0000-0000-000000000001'),  -- X3354 → IR
    ('m0000000-0000-0000-0000-000000000001', 's0000000-0000-0000-0000-000000000002'),  -- X3354 → FDR
    ('m0000000-0000-0000-0000-000000000002', 's0000000-0000-0000-0000-000000000001'),  -- X3554 → IR
    ('m0000000-0000-0000-0000-000000000002', 's0000000-0000-0000-0000-000000000002'),  -- X3554 → FDR
    ('m0000000-0000-0000-0000-000000000003', 's0000000-0000-0000-0000-000000000001'),  -- X5107 → IR
    ('m0000000-0000-0000-0000-000000000003', 's0000000-0000-0000-0000-000000000002');  -- X5107 → FDR

-- 线体
INSERT INTO production_lines (id, line_code, line_name, model_id, line_type, line_category, area_id, standard_uph, actual_uph, run_status, is_npi) VALUES
    ('b0000000-0000-0000-0000-000000000001', 'DB03', 'DB03线', 'm0000000-0000-0000-0000-000000000003', 'NPI', 'auto', 'a0000000-0000-0000-0000-000000000010', NULL, NULL, 'running', TRUE),
    ('b0000000-0000-0000-0000-000000000002', 'CC12', 'CC12线', 'm0000000-0000-0000-0000-000000000001', 'MP',  'low_speed', 'a0000000-0000-0000-0000-000000000006', NULL, NULL, 'stopped', FALSE),
    ('b0000000-0000-0000-0000-000000000003', 'CC13', 'CC13线', 'm0000000-0000-0000-0000-000000000001', 'MP',  'high_speed', 'a0000000-0000-0000-0000-000000000006', NULL, NULL, 'running', FALSE),
    ('b0000000-0000-0000-0000-000000000004', 'A01',  'A01线',  'm0000000-0000-0000-0000-000000000001', 'MP',  'auto', 'a0000000-0000-0000-0000-000000000001', NULL, NULL, 'running', FALSE),
    ('b0000000-0000-0000-0000-000000000005', 'A02',  'A02线',  'm0000000-0000-0000-0000-000000000002', 'MP',  'high_speed', 'a0000000-0000-0000-0000-000000000001', NULL, NULL, 'running', FALSE);

-- 线体-站别关联
INSERT INTO line_stations (line_id, station_id) VALUES
    ('b0000000-0000-0000-0000-000000000001', 's0000000-0000-0000-0000-000000000001'),  -- DB03 → IR
    ('b0000000-0000-0000-0000-000000000001', 's0000000-0000-0000-0000-000000000002'),  -- DB03 → FDR
    ('b0000000-0000-0000-0000-000000000002', 's0000000-0000-0000-0000-000000000001'),  -- CC12 → IR
    ('b0000000-0000-0000-0000-000000000002', 's0000000-0000-0000-0000-000000000002'),  -- CC12 → FDR
    ('b0000000-0000-0000-0000-000000000003', 's0000000-0000-0000-0000-000000000001'),  -- CC13 → IR
    ('b0000000-0000-0000-0000-000000000003', 's0000000-0000-0000-0000-000000000002'),  -- CC13 → FDR
    ('b0000000-0000-0000-0000-000000000004', 's0000000-0000-0000-0000-000000000001'),  -- A01 → IR
    ('b0000000-0000-0000-0000-000000000004', 's0000000-0000-0000-0000-000000000002'),  -- A01 → FDR
    ('b0000000-0000-0000-0000-000000000005', 's0000000-0000-0000-0000-000000000001'),  -- A02 → IR
    ('b0000000-0000-0000-0000-000000000005', 's0000000-0000-0000-0000-000000000002');  -- A02 → FDR

-- ============================================================
-- 人员数据（ID 由数据库自动生成 UUID，不指定 id）
-- ============================================================
INSERT INTO personnel (name, job_number, email, status, ma_number, ma_password, department_number, department_id, job_id, position, birthday, entry_date, start_date, quit_date, census_register, sex, degree, school, professional, address, nation, phone, cornet, photo_path, signature_path) VALUES
('涂雄', 'H009722', 'Xiong_Tu@simplo.com.cn', 1, '2', '418', 'NHP2200-F-TE', NULL, NULL, '副理', NULL, '2015-07-07', '2011-03-05', NULL, '重庆', 1, '大专', '江南大学', '机械制造与自动化', '小康村庐山园4区', NULL, '15062491916', '74315', '1594602240696.png', '1680077758960.png'),
('高利芳', 'C130846', 'Lifang_Gao@simplo.com.cn', 1, '3', '879', 'NCM0501-ENG-TE', NULL, NULL, '工程師一', NULL, '2011-03-12', '2011-03-12', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('李萬松', 'C128770', 'Wansong_Li@simplo.com.cn', 1, '4', '657', 'NCM0511-TE2', NULL, NULL, '資深工程師', NULL, '2011-04-01', '2011-04-01', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('沈敏伶', 'H035218', 'sml_shen@simplo.com.cn', 1, '5', '855', 'NHP2200-F-TE', NULL, NULL, '副理', NULL, '2023-10-26', '2011-04-07', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('鄒偉誠', 'C128790', 'weicheng_zou@simplo.com.cn', 1, '6', '356', 'NCM0501-ENG-TE', NULL, NULL, '經理', NULL, '2011-04-08', '2011-04-08', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('李亞楠', 'C128879', 'Leo_Lee@simplo.com.cn', 1, '1', '677', 'NCM0511-TE2', NULL, NULL, '資深經理', NULL, '2011-05-19', '2011-05-19', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, '75608', '1594604200537.png', NULL),
('齊燦燦', 'H017736', 'Caca_Qi@simplo.com.cn', 1, '7', '860', 'NHP3200-P-TE', NULL, NULL, '資深工程師', NULL, '2016-03-26', '2011-07-13', NULL, '安徽', 1, '本科', '安徽理工大学', '电子信息工程', '厂区宿舍D栋', NULL, '15051776337', '74313', '1594602685767.png', '1669942776154.png'),
('徐嘉', 'C163122', 'David_Xu@simplo.com.cn', 1, '8', '757', 'NCM0511-TE2', NULL, NULL, '資深工程師', NULL, '2012-07-23', '2012-07-23', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('顧健', 'H035226', 'Jack_Ku@simplo.com.cn', 1, '9', '599', 'NHP2200-F-TE', NULL, NULL, '主任工程師', NULL, '2023-10-26', '2012-10-15', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('楊毅', 'H035229', 'Solomon_Yang@simplo.com.cn', 1, '10', '563', 'NHP2200-F-TE', NULL, NULL, '助理工程師', NULL, '2023-10-26', '2013-05-09', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('王大偉', 'H035233', 'Wdw_Wang@simplo.com.cn', 1, '11', '216', 'NHP2200-F-TE', NULL, NULL, '助理工程師', NULL, '2023-10-26', '2013-08-17', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('王成祥', 'H026792', 'Oceans_Wang@simplo.com.cn', 1, '12', '784', 'NHP2200-F-TE', NULL, NULL, '領班', '1980-04-18', '2017-03-26', '2013-09-06', NULL, '江苏盐城阜宁县板湖镇', 1, '高中', '阜宁县高中', NULL, '厂区宿舍B栋', NULL, '13812820529', '74591', '1634805872639.png', '1669941760861.png'),
('梁飛星', 'H099450', NULL, 4, '13', '759', 'NHP2200-F-TE', NULL, NULL, '技術員', NULL, '2024-12-26', '2014-02-20', '2026-04-30', NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('岳宗旭', 'H026704', 'Sunny_Yun@simplo.com.cn', 1, '14', '958', 'NHP2200-F-TE', NULL, NULL, '領班', '1985-09-09', '2017-03-26', '2014-03-06', NULL, '河南省臺前縣', 1, '大专', NULL, NULL, '小康村5區28號', NULL, '13646230315', NULL, '1602815445573.png', '1669943296959.png'),
('王中圳', 'H026693', 'ZZ_Wang@simplo.com.cn', 1, '15', '303', 'NHP2200-F-TE', NULL, NULL, '技術員', NULL, '2017-03-26', '2014-05-24', NULL, '安徽省宿州市萧县王寨程庄村', 1, '大专', '萧县第一中学', NULL, '厂区宿舍B栋224', NULL, '15151695325', '76647', '1607155869462.png', '1669941716783.png'),
('張新政', 'H026116', 'Brent_zhang@simplo.com.cn', 1, '16', '770', 'NHP2200-F-TE', NULL, NULL, '資深工程師', NULL, '2017-02-27', '2014-05-27', NULL, '河南周口', 1, '大专', '西南交通大學', '工商企業管理', '小康村庐山苑3区262', NULL, '15050318046', '74670', '1594602472661.png', '1669943041933.png'),
('戴曉星', 'H035234', 'Xiaoxing_Dai@simplo.com.cn', 1, '17', '921', 'NHP2200-F-TE', NULL, NULL, '資深工程師', NULL, '2023-10-26', '2014-06-20', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '1679642352170.png', NULL),
('丁澤明', 'C180721', 'Zeming_Ding@simplo.com.cn', 1, '18', '901', 'NCM0501-ENG-TE', NULL, NULL, '高級工程師', NULL, '2014-07-23', '2014-07-23', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('邵志剛', 'C180953', 'Gang_Shao@simplo.com.cn', 1, '19', '517', 'NCM0511-TE2', NULL, NULL, '高級工程師', NULL, '2015-03-03', '2015-03-03', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('李林', 'C209251', 'Linson_lee@simplo.com.cn', 1, '20', '135', 'NCM0511-TE2', NULL, NULL, '經理', NULL, '2015-04-03', '2015-04-03', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('李坤', 'H026124', 'TK_Li@simplo.com.cn', 1, '21', '748', 'NHP2200-F-TE', NULL, NULL, '主任', '1990-03-14', '2017-02-27', '2015-05-27', NULL, NULL, 1, '大专', '鄭州交通職業技術學院', '汽車檢測與維修', '金湖社区宝龙', NULL, '15050356540', '74277', '1594601479669.png', '1669943074376.png'),
('黃暉', 'C257834', 'Hui_huang@simplo.com.cn', 1, '22', '584', 'NCM0511-TE2', NULL, NULL, '工程師二', NULL, '2017-03-26', '2015-12-04', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('范笑笑', 'H021822', 'barnett_fan@simplo.com.cn', 1, '23', '267', 'NHP3200-P-TE', NULL, NULL, '工程師二', NULL, '2016-08-26', '2016-06-16', NULL, '河南省新蔡縣', 1, '本科', '周口師範學院', '光電子技術科學', '廠區宿舍F栋', NULL, '13915455349', '74867', '1594602040942.png', '1669943375832.png'),
('馬志輝', 'C258121', 'Mzh_Ma@simplo.com.cn', 1, '24', '577', 'NCM0511-TE2', NULL, NULL, '助理工程師', NULL, '2017-03-26', '2016-07-15', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('史來鑫', 'H035239', 'Laixin_Shi@simplo.com.cn', 1, '25', '482', 'NHP2200-F-TE', NULL, NULL, '助理工程師', NULL, '2023-10-26', '2016-07-15', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('王洛飛', 'H026778', 'Larry_Wang@simplo.com.cn', 1, '26', '664', 'NHP2200-F-TE', NULL, NULL, '工程師二', '1993-08-18', '2017-03-26', '2016-08-25', NULL, '河南省洛陽市', 1, '大专', '江蘇大學', '企業管理', '厂区宿舍B栋', NULL, '19522731194', '76162', '1594600276121.png', '1669941791544.png'),
('吳佳', 'H060217', 'Latboms_Wu@simplo.com.cn', 1, '27', '864', 'NHP2200-F-TE', NULL, NULL, '資深工程師', NULL, '2019-11-26', '2016-11-15', NULL, '常熟', 1, '本科', '南京信息工程大学', '計算機應用', '常熟碧溪', '漢族', '13601553768', '74549', '1594605070284.png', '1669942883888.png'),
('張亮', 'H009494', 'Mirco_Zhang@simplo.com.cn', 1, '28', '499', 'NHP3200-P-TE', NULL, NULL, '工程師一', '1985-06-13', '2017-07-21', '2017-07-21', NULL, '江西省九江市九江市岷山縣', 1, '大专', '九江技術學院', '應用電子技術', '新世電子E棟114', NULL, '13773074015', '76439', '1594602379893.png', '1669942958550.png'),
('張豔陽', 'H035247', 'Yy_Zhang@simplo.com.cn', 1, '29', '877', 'NHP2200-F-TE', NULL, NULL, '助理工程師', NULL, '2023-10-26', '2017-07-26', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('劉明', 'H031295', 'King_Liu@simplo.com.cn', 1, '30', '117', 'NHP3200-P-TE', NULL, NULL, '助理工程師', NULL, '2017-09-02', '2017-09-02', NULL, '安慶', 1, '大专', '北京科技經營管理學院', '機電一體化', '小康廬山苑4區', NULL, '13637159101', '74194', '1594602704383.png', '1669942203671.png'),
('金寶', 'H099451', NULL, 1, '31', '759', 'NHP2200-F-TE', NULL, NULL, '技術員', NULL, '2024-12-26', '2017-09-16', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('李佳杰', 'H035249', 'Jiajie_Li@simplo.com.cn', 1, '32', '951', 'NHP2200-F-TE', NULL, NULL, '高級工程師', NULL, '2023-10-26', '2017-12-01', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('戴小雨', 'H032779', 'Rain_dai@simplo.com.cn', 1, '33', '122', 'NHP2200-F-TE', NULL, NULL, '工程師二', '1992-04-05', '2018-06-22', '2018-06-22', NULL, '江蘇蘇州', 1, '本科', '江蘇師範大學', '計算機科學與技術', '小康廬山苑5區', NULL, '18351791012', '74452', '1594602854168.png', '1669943633967.png'),
('李欣', 'H099448', 'Qunne_Li@simplo.com.cn', 1, '34', '202', 'NHP2200-F-TE', NULL, NULL, '技術員', NULL, '2024-12-26', '2018-10-18', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('陳俊杰', 'H035270', 'Junjie_Chen@simplo.com.cn', 1, '35', '172', 'NHP2200-F-TE', NULL, NULL, '助理工程師', NULL, '2023-10-26', '2018-11-02', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('唐佳杰', 'H035271', 'Jack_Tang@simplo.com.cn', 1, '36', '163', 'NHP2200-F-TE', NULL, NULL, '工程師一', NULL, '2023-10-26', '2018-12-11', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('鄭俊宏', 'H099452', 'Orson_Cheng@simplo.com.cn', 1, '37', '137', 'NHP2200-F-TE', NULL, NULL, '經理', NULL, '2024-12-26', '2019-04-09', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('鄭建成', 'H052095', 'Jiancheng_zheng@smiplo.com.cn', 1, '38', '354', 'NHP3200-P-TE', NULL, NULL, '技術員', '1996-10-24', '2019-05-17', '2019-05-17', NULL, '江蘇省連雲港', 1, '中专', '江苏东海中等专业学校', '机电一体化', '厂区宿舍F栋', NULL, '18351779852', '76040', '1594602774402.png', '1669943418715.png'),
('唐峰', 'H033000', 'Feng_Tang@simplo.com.cn', 1, '39', '875', 'NHP2200-F-TE', NULL, NULL, '高級工程師', '1990-05-17', '2019-07-23', '2019-07-23', NULL, '江蘇省連雲港贛榆縣', 1, '大专', '常州信息职业技术学院', '应用电子技术', '和光晨樾花园', '漢', '15995950529', '76141', '1594602168912.png', '1669943445706.png'),
('李攀攀', 'H054646', 'Curry_li@simplo.com.cn', 1, '40', '214', 'NHP3200-P-TE', NULL, NULL, '技術員', NULL, '2019-07-25', '2019-07-25', NULL, '甘肅省慶陽市', 1, '大专', '甘肃工业职业技术学院', '汽车检测与维修技术', '厂区宿舍E栋', '漢', '18550931053', NULL, '1594601692280.png', '1669943142609.png'),
('張志艷', 'H033003', 'Zoe_Zhang@simplo.com.cn', 1, '41', '571', 'NHP2200-F-TE', NULL, NULL, '工程師一', NULL, '2019-07-26', '2019-07-26', NULL, '江蘇省常熟市', 2, '本科', '江蘇師範大學科文學院', '電氣工程及其自動化', '江蘇省常熟市琴川街道', '漢', '13962482073', '73367', '1594602324903.png', '1669942926626.png'),
('孫虎杰', 'C324005', 'Derek_Sun@simplo.com.cn', 1, '42', '435', 'NCM0511-TE2', NULL, NULL, '資深工程師', NULL, '2019-09-17', '2019-09-17', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('郭苗苗', 'C324004', 'MiaoMiao_Guo@simplo.com.cn', 1, '43', '457', 'NCM0501-ENG-TE', NULL, NULL, '工程師二', NULL, '2019-09-17', '2019-09-17', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, '18012601139', NULL, NULL, NULL),
('金殿', 'C324047', 'Dian_Jin@simplo.com.cn', 1, '44', '624', 'NCM0501-ENG-TE', NULL, NULL, '工程師二', NULL, '2019-11-22', '2019-11-22', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, '18961783889', NULL, NULL, NULL),
('紀小飛', 'H099454', NULL, 1, '45', '131', 'NHP2200-F-TE', NULL, NULL, '技術員', NULL, '2024-12-26', '2019-11-25', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('陳曦', 'H033129', 'Xi_chen@simplo.com.cn', 1, '46', '136', 'NHP2200-F-TE', NULL, NULL, '工程師二', '1992-09-26', '2020-04-17', '2020-04-17', NULL, '江蘇省常熟市古里鎮下甲村', 1, '本科', '常熟理工學院', '光伏', '江蘇省常熟市古里鎮下甲村', NULL, '15895609604', '76538', '1594601971235.png', '1669943348885.png'),
('張興鑫', 'H099455', NULL, 1, '47', '725', 'NHP2200-F-TE', NULL, NULL, '作業員', NULL, '2024-12-26', '2020-05-08', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('樊世河', 'H033159', 'River_Fan@simplo.com.cn', 1, '48', '514', 'NHP3200-P-TE', NULL, NULL, '技術員', NULL, '2020-05-12', '2020-05-12', NULL, '江苏', 1, '大专', '淮海工學院', '計算機信息管理', '厂区宿舍B栋', '漢', '15251237675', '76528', '1701131791941.png', '1720766295170.png'),
('張國鋒', 'C358112', 'Guofeng_Zhang@simplo.com.cn', 1, '49', '967', 'NCM0501-ENG-TE', NULL, NULL, '作業員', NULL, '2020-10-29', '2020-10-29', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, '15978603023', NULL, NULL, NULL),
('張迪', 'C360126', 'Andi_zhang@simplo.com.cn', 1, '50', '422', 'NCM0511-TE2', NULL, NULL, '技術員', NULL, '2021-01-14', '2021-01-14', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('金高霞', 'H099456', NULL, 1, '51', '647', 'NHP2200-F-TE', NULL, NULL, '作業員', NULL, '2024-12-26', '2021-02-23', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('賈歡歡', 'H033654', 'Huanhuan_jia@simplo.com.cn', 1, '52', '122', 'NHP3200-P-TE', NULL, NULL, '技術員', '1990-04-01', '2023-05-26', '2021-03-05', NULL, '河南安陽', 2, '中专', '淇濱學校', '計算機', '廠區宿舍B棟507', '漢', '18238585968', NULL, '1692692809565.png', '1677487783556.png'),
('陳亞超', 'C366107', 'Yachao_Chen@simplo.com.cn', 1, '53', '313', 'NCM0501-ENG-TE', NULL, NULL, '工程師一', NULL, '2021-05-14', '2021-05-14', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('吳永祥', 'H033357', 'Kevin_Wu@simplo.com.cn', 1, '54', '291', 'NHP2200-F-TE', NULL, NULL, '工程師二', '1985-09-10', '2021-06-11', '2021-06-11', NULL, '甘肅省武威市古浪縣黑松驛鎮小坡村', 1, '大专', '西安工業大學', '機電一體化', '宿舍區F棟204', NULL, '18306238568', '76947', '1634800334468.png', '1669942830765.png'),
('馮軍強', 'H081548', 'Junqiang_Feng@simplo.com.cn', 1, '55', '657', 'NHP3200-P-TE', NULL, NULL, '技術員', '1993-11-05', '2021-08-31', '2021-08-31', NULL, '山西省運城市夏縣', 1, '大专', '運城職業技術學院', '建築工程技術', '廠區E栋', '漢', '18635965563', NULL, '1667981519922.png', '1669963791934.png'),
('徐敏', 'H033398', 'Alex_Xu@simplo.com.cn', 1, '56', '557', 'NHP3200-P-TE', NULL, NULL, '助理工程師', '1992-10-10', '2021-10-26', '2021-10-26', NULL, '江蘇泰州', 1, '本科', '計算機泰州學院', '計算機', '厂区宿舍B栋', NULL, '15052408619', '76506', '1594602219630.png', '1669943467236.png'),
('甘婉婷', 'C377500', 'Wanting_Gan@simplo.com.cn', 1, '57', '236', 'NCM0501-ENG-TE', NULL, NULL, '作業員', NULL, '2022-02-15', '2022-02-15', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, '18051483730', NULL, NULL, NULL),
('方升', 'H033445', 'Sheng_Fang@simplo.com.cn', 1, '58', '448', 'NHP3200-P-TE', NULL, NULL, '助理工程師', NULL, '2022-02-25', '2022-02-25', NULL, '安徽省', 1, '大专', '合肥科技職業學院', '軟件技術', '廠區宿舍F棟109', '漢', '17356663596', NULL, '1652755049166.png', '1669941601182.png'),
('李哲', 'C366350', 'Zhe_Li@simplo.com.cn', 1, '59', '120', 'NCM0511-TE2', NULL, NULL, '助理工程師', NULL, '2022-07-08', '2022-07-08', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, '15206231797', '76136', NULL, NULL),
('王世坤', 'C366397', 'Kun_Wang@simplo.com.cn', 4, '60', '817', 'NCM0511-TE2', NULL, NULL, '技術員', NULL, '2022-11-04', '2022-11-04', '2026-04-16', NULL, 1, NULL, NULL, NULL, NULL, NULL, '13546611643', NULL, NULL, NULL),
('王彥云', 'H033644', 'Yanyun_wang@simplo.com.cn', 1, '61', '518', 'NHP3200-P-TE', NULL, NULL, '技術員', '1990-02-16', '2023-05-05', '2023-05-05', NULL, '河南省清豐縣馬村嚮', 2, '高中', '飛龍高中', NULL, '小康村', '漢', '15371502296', NULL, '1683793539471.png', '1683536164697.png'),
('李梓恒', 'C391395', 'Ziheng_Li@simplo.com.cn', 1, '62', '117', 'NCM0511-TE2', NULL, NULL, '技術員', NULL, '2023-05-06', '2023-05-06', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('郭兆喜', 'H033677', 'Petch_Guo@simplo.com.cn', 1, '63', '599', 'NHP3200-P-TE', NULL, NULL, '技術員', '2004-02-13', '2023-09-08', '2023-09-08', NULL, '河北省邢台市', 1, '大专', '河北軟件職業技術學院', '軟件開發', '廠區宿舍F棟', '漢', '15103199205', NULL, '1694419296274.png', '1694419296337.png'),
('徐子健', 'H033679', 'Zijian_Xu@simplo.com.cn', 1, '64', '118', 'NHP2200-F-TE', NULL, NULL, '助理工程師', '1999-08-26', '2023-09-12', '2023-09-12', NULL, '江苏省徐州市', 1, '本科', '苏州科技大学', '计算机科学与技术', '常熟市桑园新村', '汉', '18552938957', NULL, '1695778765356.png', '1694758909504.png'),
('任可', 'H033682', 'Ke_Ren@simplo.com.cn', 1, '65', '149', 'NHP3200-P-TE', NULL, NULL, '助理工程師', '1990-05-16', '2023-09-22', '2023-09-22', NULL, '安徽省亳州市', 1, '大专', '电子科技大学', '机电一体化', '三一重工', '汉', '15868481021', NULL, '1695778728948.png', '1695605068199.png'),
('董媛霞', 'H033684', 'Dale_Dong@simplo.com.cn', 1, '66', '700', 'NHP3200-P-TE', NULL, NULL, '助理工程師', '1987-08-13', '2023-10-13', '2023-10-13', NULL, '甘肅省古浪縣', 2, '大专', '常熟理工學院', '工商企業管理', '小康村', '汉', '17262944516', NULL, '1697624384615.png', '1697507463522.png'),
('李文杰', 'H033697', 'Max_Li@simplo.com.cn', 1, '67', '419', 'NHP3200-P-TE', NULL, NULL, '技術員', '2001-11-01', '2023-12-08', '2023-12-08', NULL, '江苏省泗阳县来安街道六塘村大庄组460号', 1, '大专', '南京交通职业技术学院', '电子信息工程技术', '江苏省常熟市东南街道薇尼诗花园西区2号楼3单元105', '汉', '15050590061', NULL, '1702089989165.png', '1702089989748.png'),
('朱愷艦', 'H033718', 'Kaijian_Zhu@simplo.com.cn', 1, '68', '144', 'NHP2200-F-TE', NULL, NULL, '工程師二', NULL, '2024-06-04', '2024-06-04', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('王帝', 'H033724', 'Felix_Wang@simplo.com.cn', 1, '69', '787', 'NHP2200-F-TE', NULL, NULL, '高級工程師', NULL, '2024-07-05', '2024-07-05', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('張龍暉', 'H113521', 'Loong_Zhang@simplo.com.cn', 1, '70', '778', 'NHP3200-P-TE', NULL, NULL, '技術員', NULL, '2026-04-26', '2025-02-20', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, '19848351348', NULL, NULL, NULL),
('李波', 'C366568', 'Boy_Lee@simplo.com.cn', 1, '71', '371', 'NCM0511-TE2', NULL, NULL, '助理工程師', NULL, '2025-03-28', '2025-03-28', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('李忠洋', 'H033791', 'Zhongyang_Li@simplo.com.cn', 1, '72', '877', 'NHP2200-F-TE', NULL, NULL, '技術員', NULL, '2025-04-11', '2025-04-11', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('劉肖朋', 'C366572', 'Xiaopeng_Liu@simplo.com.cn', 1, '73', '565', 'NCM0511-TE2', NULL, NULL, '工程師一', NULL, '2025-04-18', '2025-04-18', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('陳佳琪', 'H033866', 'Jiaqi_Chen@simplo.com.cn', 1, '74', '817', 'NHP2200-F-TE', NULL, NULL, '技術員', NULL, '2025-08-01', '2025-08-01', NULL, NULL, 2, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('顧雨歡', 'H033928', 'Yvonne_Gu@simplo.com.cn', 1, '75', '214', 'NHP3200-P-TE', NULL, NULL, '助理工程師', '2002-04-09', '2025-11-11', '2025-11-11', NULL, '常熟', 2, '本科', '南通理工學院', '酒店管理', '常熟古里', '漢族', '15262501913', NULL, NULL, '1767339044165.png'),
('林茅為惠', 'H033944', 'Whui_LM@simplo.com.cn', 1, '76', '165', 'NHP3200-P-TE', NULL, NULL, '技術員', NULL, '2025-12-23', '2025-12-23', NULL, NULL, 2, '本科', NULL, NULL, NULL, '漢族', '18361295561', NULL, NULL, '1767339074896.png'),
('宋浩東', 'C402463', 'Haodong_Song@simplo.com.cn', 1, '77', '652', 'NCM0501-ENG-TE', NULL, NULL, '工程師一', NULL, '2026-02-06', '2026-02-06', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL),
('周國彬', 'H033973', 'Bey_Zhou@simplo.com.cn', 1, '78', '917', 'NHP3200-P-TE', NULL, NULL, '技術員', NULL, '2026-03-17', '2026-03-17', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, '18550489465', NULL, NULL, NULL),
('王帥', 'C402477', 'Shuai_Wang@simplo.com.cn', 1, '79', '829', 'NCM0511-TE2', NULL, NULL, '工程師二', NULL, '2026-03-31', '2026-03-31', NULL, NULL, 1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL);

-- 为所有人员创建状态记录（ID 自动生成）
INSERT INTO personnel_status (personnel_id, status)
SELECT id, 'idle' FROM personnel;

-- 机种-机种类型-站别通道配置
INSERT INTO line_station_channels (model_id, line_category, station_id, channel_count) VALUES
    ('m0000000-0000-0000-0000-000000000003', 'auto',       's0000000-0000-0000-0000-000000000004', 4),   -- X5107 自动线 → FT: 4
    ('m0000000-0000-0000-0000-000000000003', 'auto',       's0000000-0000-0000-0000-000000000001', 1),   -- X5107 自动线 → IR: 1
    ('m0000000-0000-0000-0000-000000000001', 'low_speed',  's0000000-0000-0000-0000-000000000002', 40),  -- X3354 低速线 → FDR: 40
    ('m0000000-0000-0000-0000-000000000001', 'low_speed',  's0000000-0000-0000-0000-000000000001', 2),   -- X3354 低速线 → IR: 2
    ('m0000000-0000-0000-0000-000000000001', 'high_speed', 's0000000-0000-0000-0000-000000000002', 64),  -- X3354 高速线 → FDR: 64
    ('m0000000-0000-0000-0000-000000000001', 'high_speed', 's0000000-0000-0000-0000-000000000001', 2),   -- X3354 高速线 → IR: 2
    ('m0000000-0000-0000-0000-000000000001', 'auto',       's0000000-0000-0000-0000-000000000002', 40),  -- X3354 自动线 → FDR: 40
    ('m0000000-0000-0000-0000-000000000001', 'auto',       's0000000-0000-0000-0000-000000000001', 2),   -- X3354 自动线 → IR: 2
    ('m0000000-0000-0000-0000-000000000002', 'high_speed', 's0000000-0000-0000-0000-000000000002', 64),  -- X3554 高速线 → FDR: 64
    ('m0000000-0000-0000-0000-000000000002', 'high_speed', 's0000000-0000-0000-0000-000000000001', 2);   -- X3554 高速线 → IR: 2
