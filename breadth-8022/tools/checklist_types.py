"""Independent MySQL 8.0.22 checks for the type and function checklist."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def integers():
    read = "SELECT id,i,b,t,s,m,CAST(bits AS UNSIGNED) FROM sc_ints ORDER BY id"
    rows = [[1,-2147483648,-9223372036854775808,-128,-32768,-8388608,0],
            [2,2147483647,9223372036854775807,127,32767,8388607,255]]
    return dict(case('reg-type-integers','五种有符号整数的边界与 BIT 回读',
                     ['13-INT','13-BIGINT','13-TINYINT','13-SMALLINT','13-MEDIUMINT','13-BIT'],
                     'integer-types bit-type',
                     '逐列写入有符号整数的两个端点，BIT(8) 分别写入全零和全一。严格模式下单独越过 TINYINT 上界，核整行未写入。',
                     [step("SET SESSION sql_mode='STRICT_ALL_TABLES'"),
                      step("CREATE TABLE sc_ints(id INT PRIMARY KEY,i INT,b BIGINT,t TINYINT,s SMALLINT,m MEDIUMINT,bits BIT(8)) ENGINE=InnoDB"),
                      step("INSERT INTO sc_ints VALUES (1,-2147483648,-9223372036854775808,-128,-32768,-8388608,b'00000000'),"
                           "(2,2147483647,9223372036854775807,127,32767,8388607,b'11111111')"),
                      step(read,rows),
                      step("INSERT INTO sc_ints(id,t) VALUES (3,128)",error=1264),
                      step(read,rows)],
                     ['DROP TABLE sc_ints']),checklist_ids=[96,97,98,99,100,101])


def strings():
    return dict(case('reg-type-strings','定长、变长、二进制和多字节字符串',
                     ['13-BINARY','13-CHAR','13-VARCHAR','13-BLOB','13-TEXT','fn.CONCAT','fn.UPPER','fn.SUBSTR'],
                     'binary-varbinary char blob string-functions',
                     '用十六进制区分定长补零、BLOB 内部零字节和文本尾空格。验证多字节截取、大小写、空串和 NULL 传播。',
                     [step("SET SESSION sql_mode='STRICT_ALL_TABLES'"),
                      step("CREATE TABLE sc_str(id INT PRIMARY KEY,b BINARY(4),c CHAR(4),v VARCHAR(4),"
                           "raw_b BLOB,body TEXT) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"),
                      step("INSERT INTO sc_str VALUES (1,X'41','A ','A ',X'410042','甲b乙'),"
                           "(2,X'','','',X'',''),(3,NULL,NULL,NULL,NULL,NULL)"),
                      step("SELECT id,HEX(b),HEX(c),HEX(v),HEX(raw_b),CHAR_LENGTH(body),OCTET_LENGTH(body) "
                           "FROM sc_str ORDER BY id",
                           [[1,'41000000','41','4120','410042',3,7],[2,'00000000','','','',0,0],
                            [3,None,None,None,None,None,None]]),
                      step("SELECT id,CONCAT(c,'/',v),UPPER(body),SUBSTR(body,2,2),SUBSTR(body,-1) "
                           "FROM sc_str ORDER BY id",
                           [[1,'A/A ','甲B乙','b乙','乙'],[2,'/','','',''],[3,None,None,None,None]])],
                     ['DROP TABLE sc_str']),checklist_ids=[102,103,104,114,116,128,129,130])


def temporal():
    read = ("SELECT CAST(dt AS CHAR),CAST(ts AS CHAR),YEAR(ts),DAYOFWEEK(ts) "
            "FROM sc_dates ORDER BY id")
    return dict(case('reg-type-temporal','日期时间的跨年与会话时区',
                     ['13-DATE','13-TIME','13-YEAR','13-DATETIME','13-TIMESTAMP','fn.YEAR','fn.DAYOFWEEK'],
                     'datetime time year date-and-time-functions',
                     '核闰日、超过一天的负时间和 YEAR。UTC 跨年时刻切换至东八区后，分别核 DATETIME 和 TIMESTAMP 的日期、星期及年份。',
                     [step("SET SESSION time_zone='+00:00'"),
                      step("CREATE TABLE sc_dates(id INT PRIMARY KEY,d DATE,t TIME,y YEAR,dt DATETIME,ts TIMESTAMP NULL) ENGINE=InnoDB"),
                      step("INSERT INTO sc_dates VALUES (1,'2024-02-29','-25:10:09',2024,'2023-12-31 19:05:06',"
                           "'2023-12-31 19:05:06'),(2,NULL,NULL,NULL,NULL,NULL)"),
                      step("SELECT CAST(d AS CHAR),CAST(t AS CHAR),CAST(y AS CHAR),YEAR(d),DAYOFWEEK(d) "
                           "FROM sc_dates ORDER BY id",[['2024-02-29','-25:10:09','2024',2024,5],[None]*5]),
                      step(read,[['2023-12-31 19:05:06','2023-12-31 19:05:06',2023,1],[None]*4]),
                      step("SET SESSION time_zone='+08:00'"),
                      step(read,[['2023-12-31 19:05:06','2024-01-01 03:05:06',2024,2],[None]*4])],
                     ['DROP TABLE sc_dates']),checklist_ids=[105,106,107,108,109,124,126])


def numeric():
    agg = "SELECT COUNT(*),COUNT(v),AVG(v)=0.75,MAX(v),MIN(v) FROM sc_nums"
    return dict(case('reg-type-numeric','浮点数、定点数与空集聚合',
                     ['13-FLOAT','13-DOUBLE','13-DECIMAL','fn.AVG','fn.COUNT','fn.MAX','fn.MIN','fn.ABS','fn.POW'],
                     'floating-point-types fixed-point-types aggregate-functions mathematical-functions',
                     '用能精确表达的二进制分数比较浮点运算。分别核定点数、NULL、空输入下的计数、均值及极值。',
                     [step("CREATE TABLE sc_nums(id INT PRIMARY KEY,f FLOAT,d DOUBLE,v DECIMAL(6,2)) ENGINE=InnoDB"),
                      step("INSERT INTO sc_nums VALUES (1,-1.5,0.125,-1.25),(2,2.5,-0.25,2.75),(3,NULL,NULL,NULL)"),
                      step("SELECT id,ABS(f)=1.5,POW(d,2)=0.015625,ABS(v),f<d FROM sc_nums ORDER BY id",
                           [[1,1,1,'1.25',1],[2,0,0,'2.75',0],[3,None,None,None,None]]),
                      step("SELECT id,f=2.5,d=-0.25 FROM sc_nums WHERE id=2",[[2,1,1]]),
                      step(agg,[[3,2,1,'2.75','-1.25']]),
                      step(agg+" WHERE id=3",[[1,0,None,None,None]]),
                      step(agg+" WHERE id=0",[[0,0,None,None,None]])],
                     ['DROP TABLE sc_nums']),checklist_ids=[110,111,112,118,119,120,121,132,134])


def structured():
    return dict(case('reg-type-structured','枚举、集合与 JSON 构造',
                     ['13-ENUM','13-SET','13-JSON','fn.JSON_ARRAY','fn.JSON_OBJECT'],
                     'enum set json json-creation-functions',
                     '比较 ENUM 序号、SET 声明顺序及位掩码。按路径核构造的对象和数组，区分 JSON null、缺失路径和 SQL NULL。',
                     [step("CREATE TABLE sc_struct(id INT PRIMARY KEY,e ENUM('a','b'),flags SET('x','y','z'),doc JSON) ENGINE=InnoDB"),
                      step("INSERT INTO sc_struct VALUES (1,'b','z,x',JSON_OBJECT('v',JSON_ARRAY(7,NULL,'甲'))),"
                           "(2,'a','',JSON_OBJECT('v',JSON_ARRAY())),(3,NULL,NULL,NULL)"),
                      step("SELECT id,e,e+0,flags,flags+0 FROM sc_struct ORDER BY id",
                           [[1,'b',2,'x,z',5],[2,'a',1,'',0],[3,None,None,None,None]]),
                      step("SELECT id,JSON_TYPE(doc),JSON_TYPE(doc->'$.v'),JSON_LENGTH(doc,'$.v'),"
                           "doc->>'$.v[0]',JSON_TYPE(doc->'$.v[1]'),doc->>'$.v[2]' FROM sc_struct ORDER BY id",
                           [[1,'OBJECT','ARRAY',3,'7','NULL','甲'],[2,'OBJECT','ARRAY',0,None,None,None],[3]+[None]*6])],
                     ['DROP TABLE sc_struct']),checklist_ids=[113,115,117,122,123])


def cases():
    return [integers(),strings(),temporal(),numeric(),structured()]
