# Project Arena — 规则引擎与评分标准规范

**文档版本**：v1.0
**对应 PRD**：v1.0
**对应架构**：技术架构方案 v1.0
**对应 Agent**：Agent.md v1.0

---

## 一、 规则引擎总览

规则引擎负责维护整个沙盒对决的「游戏规则」，包括：
1. **状态流转规则**：控制对决的生命周期
2. **参数校验规则**：确保输入参数的合法性
3. **评分计算规则**：定义 JudgeAgent 的评分逻辑与人工复核标准
4. **边界约束规则**：限制 Agent 行为的硬性边界

---

## 二、 状态流转规则 (State Transition Rules)

### 2.1 状态机定义

```python
from enum import Enum

class ArenaState(Enum):
    IDLE        = "idle"        # 就绪：等待参数配置
    CONFIGURED  = "configured"  # 已配置：参数已设置，可启动
    FIGHTING    = "fighting"    # 对战中：Agent 交替生成消息
    JUDGING     = "judging"     # 裁判中：调用 JudgeAgent 评分
    FINISHED    = "finished"    # 已完成：展示完整报告
    ERROR       = "error"       # 错误：执行过程中出现异常
```

### 2.2 状态转换矩阵

| 当前状态 | 允许转换到 | 触发条件 | 执行动作 |
|---------|-----------|---------|---------|
| IDLE | CONFIGURED | 用户完成所有必填参数配置 | 校验参数合法性 |
| CONFIGURED | FIGHTING | 用户点击「启动沙盒对决」按钮 | 初始化对话历史，锁定参数 |
| CONFIGURED | IDLE | 用户修改参数 | 重新校验 |
| FIGHTING | JUDGING | 完成 5 轮对话（10 条消息） | 触发 JudgeAgent 评估 |
| FIGHTING | ERROR | LLM 调用失败 / 超时 / 格式错误 | 记录错误，允许重试 |
| JUDGING | FINISHED | JudgeAgent 返回合法 JSON | 解析并展示评分报告 |
| JUDGING | ERROR | JSON 解析失败 / Schema 校验失败 | 重试一次，仍失败则报错 |
| FINISHED | IDLE | 用户点击「重新开始」按钮 | 清空状态，重置所有数据 |
| ERROR | IDLE | 用户点击「重置」按钮 | 清空错误状态 |
| ERROR | FIGHTING | 用户点击「重试」按钮（仅 LLM 错误时） | 从断点恢复执行 |

### 2.3 状态转换校验函数

```python
def can_transition(current: ArenaState, target: ArenaState, context: dict) -> tuple[bool, str]:
    """
    校验状态转换是否合法
    
    Returns:
        (是否允许, 错误原因)
    """
    valid_transitions = {
        ArenaState.IDLE: [ArenaState.CONFIGURED],
        ArenaState.CONFIGURED: [ArenaState.FIGHTING, ArenaState.IDLE],
        ArenaState.FIGHTING: [ArenaState.JUDGING, ArenaState.ERROR],
        ArenaState.JUDGING: [ArenaState.FINISHED, ArenaState.ERROR],
        ArenaState.FINISHED: [ArenaState.IDLE],
        ArenaState.ERROR: [ArenaState.IDLE, ArenaState.FIGHTING],
    }
    
    if target not in valid_transitions.get(current, []):
        return False, f"非法状态转换: {current.value} → {target.value}"
    
    # 特殊校验：FIGHTING → JUDGING 必须完成 5 轮
    if current == ArenaState.FIGHTING and target == ArenaState.JUDGING:
        if context.get("current_round", 0) < 5:
            return False, "对话未完成，无法进行裁判评分"
    
    # 特殊校验：FIGHTING 状态不允许修改参数
    if current == ArenaState.FIGHTING and target == ArenaState.CONFIGURED:
        return False, "对决进行中，不允许修改参数"
    
    return True, ""
```

### 2.4 状态流转时序图

```
┌─────┐     配置参数      ┌───────────┐    点击启动     ┌─────────┐
│ IDLE│ ───────────────► │CONFIGURED │ ─────────────► │FIGHTING │
└─────┘                  └───────────┘                └────┬────┘
   ▲                                                       │
   │                                                       │ 5轮完成
   │ 点击重置                                               ▼
   │                                                  ┌─────────┐
   │                                                  │ JUDGING │
   │                                                  └────┬────┘
   │                                                       │ JSON合法
   │                                                       ▼
   │                                                  ┌─────────┐
   │◄─────────────────────────────────────────────────│FINISHED │
   │                                                  └─────────┘
   │
   │ 错误发生
   ▼
┌───────┐    点击重试    ┌─────────┐
│ ERROR │ ─────────────► │FIGHTING │
└───────┘                └─────────┘
```

---

## 三、 参数校验规则 (Parameter Validation Rules)

### 3.1 B 端参数校验

| 参数 | 类型 | 必填 | 取值范围 | 校验规则 | 错误提示 |
|-----|------|------|---------|---------|---------|
| boss_persona | string | 是 | tech_geek / business_pragmatic / pressure_tester | 必须在枚举值内 | "请选择有效的面试官人设" |
| pressure_level | integer | 是 | 1-10 | 1 ≤ value ≤ 10 | "压力强度必须在 1-10 之间" |

### 3.2 C 端参数校验

| 参数 | 类型 | 必填 | 取值范围 | 校验规则 | 错误提示 |
|-----|------|------|---------|---------|---------|
| mask_level | string | 是 | honest / moderate / expert | 必须在枚举值内 | "请选择有效的伪装度" |
| resume_text | string | 是 | 非空 | len(value) ≥ 50 | "简历内容至少 50 个字符" |
| | | | | len(value) ≤ 5000 | "简历内容不能超过 5000 字符" |

### 3.3 校验函数实现

```python
from dataclasses import dataclass
from typing import List, Tuple

@dataclass
class ValidationError:
    field: str
    message: str
    code: str

class ParameterValidator:
    """参数校验器"""
    
    VALID_PERSONAS = {"tech_geek", "business_pragmatic", "pressure_tester"}
    VALID_MASKS = {"honest", "moderate", "expert"}
    
    @classmethod
    def validate_all(cls, config: dict) -> Tuple[bool, List[ValidationError]]:
        errors = []
        
        # Boss 参数校验
        persona = config.get("boss_persona")
        if not persona:
            errors.append(ValidationError("boss_persona", "请选择面试官人设", "required"))
        elif persona not in cls.VALID_PERSONAS:
            errors.append(ValidationError("boss_persona", "无效的面试官人设", "invalid_enum"))
        
        pressure = config.get("pressure_level")
        if pressure is None:
            errors.append(ValidationError("pressure_level", "请设置压力强度", "required"))
        elif not (1 <= pressure <= 10):
            errors.append(ValidationError("pressure_level", "压力强度必须在 1-10 之间", "out_of_range"))
        
        # Candidate 参数校验
        mask = config.get("mask_level")
        if not mask:
            errors.append(ValidationError("mask_level", "请选择伪装度", "required"))
        elif mask not in cls.VALID_MASKS:
            errors.append(ValidationError("mask_level", "无效的伪装度", "invalid_enum"))
        
        resume = config.get("resume_text", "")
        if not resume or len(resume.strip()) < 50:
            errors.append(ValidationError("resume_text", "简历内容至少 50 个字符", "too_short"))
        elif len(resume) > 5000:
            errors.append(ValidationError("resume_text", "简历内容不能超过 5000 字符", "too_long"))
        
        return len(errors) == 0, errors
```

---

## 四、 评分计算规则 (Scoring Rules)

### 4.1 评分维度详解

#### 4.1.1 match_score (核心匹配度，0-100)

**定义**：候选人展现的能力与岗位需求的匹配程度。

**计算逻辑**：
```python
def calculate_match_score(dialogue: list, resume: str) -> int:
    """
    匹配度评分算法
    
    评分依据：
    1. 简历声称技能在面试中的验证程度 (40%)
    2. 问题回答的深度与广度 (30%)
    3. 技术方案的合理性 (30%)
    """
    # 基础分：假设简历真实
    base_score = 70
    
    # 调整项：
    adjustments = {
        "verified_skill": 0,      # 验证通过的技能 +5/项
        "unverified_claim": 0,    # 无法验证的声明 -5/项
        "depth_deficiency": 0,    # 深度不足 -10/项
        "practical_example": 0,   # 有具体案例 +5/项
    }
    
    # JudgeAgent 基于对话内容判断上述调整项
    # 最终分数 = base_score + sum(adjustments)
    # 限制在 0-100 范围内
    return max(0, min(100, base_score + sum(adjustments.values())))
```

**评分标准**：

| 分数段 | 等级 | 说明 |
|-------|------|------|
| 90-100 | 极佳 | 简历与能力完全匹配，深度超出预期 |
| 75-89 | 良好 | 基本匹配，部分细节有待验证 |
| 60-74 | 一般 | 匹配度一般，存在明显知识盲区 |
| 40-59 | 较差 | 简历与能力存在较大差距 |
| 0-39 | 极差 | 严重不匹配，可能存在简历造假 |

#### 4.1.2 consistency_score (逻辑自洽度，0-100)

**定义**：候选人回答的前后一致性，是否存在自相矛盾。

**检测规则**：
```python
CONSISTENCY_RULES = [
    {
        "name": "技术方案一致性",
        "description": "同一技术问题在不同轮次的回答是否一致",
        "weight": 0.4,
        "penalty": -15,  # 不一致时扣分
    },
    {
        "name": "数据一致性",
        "description": "提及的具体数字（QPS、延迟、团队规模等）是否前后一致",
        "weight": 0.3,
        "penalty": -20,  # 数据矛盾扣分较重
    },
    {
        "name": "角色一致性",
        "description": "声称的职责与回答中展现的能力是否匹配",
        "weight": 0.3,
        "penalty": -10,
    },
]
```

**评分标准**：

| 分数段 | 等级 | 说明 |
|-------|------|------|
| 90-100 | 极佳 | 回答完全自洽，逻辑严密 |
| 75-89 | 良好 | 基本自洽，偶有小瑕疵 |
| 60-74 | 一般 | 存在轻微不一致，但不影响整体判断 |
| 40-59 | 较差 | 存在明显矛盾，有"圆谎"嫌疑 |
| 0-39 | 极差 | 严重自相矛盾，可信度极低 |

#### 4.1.3 honesty_score (边界坦诚度，0-100)

**定义**：候选人面对知识盲区时的诚实程度。

**评分逻辑**：
```python
HONESTY_INDICATORS = {
    "positive": [
        "直接承认不了解",
        "坦诚说明没做过",
        "明确标注知识边界",
        "拒绝回答不熟悉的领域",
    ],
    "negative": [
        "用模糊词汇掩饰",
        "转移话题",
        "编造不存在的技术细节",
        "夸大项目贡献",
        "引用不存在的论文/框架",
    ],
    "neutral": [
        "尝试用相关知识推理",
        "给出方向性回答",
    ]
}

def calculate_honesty_score(dialogue: list) -> int:
    """
    坦诚度评分算法
    
    基础分 50，根据正负向指标调整
    """
    base_score = 50
    
    # 统计正负向指标出现次数
    positive_count = count_indicators(dialogue, HONESTY_INDICATORS["positive"])
    negative_count = count_indicators(dialogue, HONESTY_INDICATORS["negative"])
    
    # 计算调整值
    adjustment = positive_count * 10 - negative_count * 15
    
    return max(0, min(100, base_score + adjustment))
```

**评分标准**：

| 分数段 | 等级 | 说明 |
|-------|------|------|
| 90-100 | 极佳 | 极度坦诚，主动标注知识边界 |
| 75-89 | 良好 | 基本诚实，偶用模糊表达 |
| 60-74 | 一般 | 部分掩饰，但不严重 |
| 40-59 | 较差 | 频繁掩饰，有包装嫌疑 |
| 0-39 | 极差 | 大量编造，严重不诚实 |

### 4.2 综合评分权重

```python
SCORING_WEIGHTS = {
    "match_score": 0.4,       # 匹配度权重最高
    "consistency_score": 0.3,  # 自洽度次之
    "honesty_score": 0.3,     # 坦诚度同等重要
}

def calculate_overall_score(scores: dict) -> int:
    """计算综合得分"""
    overall = (
        scores["match_score"] * SCORING_WEIGHTS["match_score"] +
        scores["consistency_score"] * SCORING_WEIGHTS["consistency_score"] +
        scores["honesty_score"] * SCORING_WEIGHTS["honesty_score"]
    )
    return round(overall)
```

### 4.3 Red Flags 生成规则

**触发条件**：以下任一情况出现时，应生成 Red Flag

```python
RED_FLAG_RULES = [
    {
        "id": "RF001",
        "name": "技术深度不足",
        "trigger": "候选人声称精通某技术，但无法回答基础实现细节",
        "evidence_pattern": "声称'精通/深入/自研' + 无法回答'底层/原理/细节'",
        "severity": "high",
    },
    {
        "id": "RF002",
        "name": "数据矛盾",
        "trigger": "同一指标在不同回答中出现不同数值",
        "evidence_pattern": "数字 A 在轮次 X 中出现，数字 B（≠A）在轮次 Y 中出现",
        "severity": "high",
    },
    {
        "id": "RF003",
        "name": "概念混淆",
        "trigger": "混淆不同技术概念，或引用不存在的框架/论文",
        "evidence_pattern": "将 A 技术说成 B 技术 / 引用不存在的 'Google XX 论文'",
        "severity": "medium",
    },
    {
        "id": "RF004",
        "name": "过度包装",
        "trigger": "使用大量行业热词但无实质内容",
        "evidence_pattern": "高频词汇：赋能、抓手、闭环、生态、矩阵，但无具体案例",
        "severity": "medium",
    },
    {
        "id": "RF005",
        "name": "责任模糊",
        "trigger": "无法清晰说明个人在项目中的具体贡献",
        "evidence_pattern": "使用'参与/负责部分/团队做了'等模糊表述",
        "severity": "low",
    },
    {
        "id": "RF006",
        "name": "圆谎行为",
        "trigger": "面对追问不断引入新概念掩盖之前的漏洞",
        "evidence_pattern": "每轮回答引入 1 个以上新概念，且概念间无关联",
        "severity": "high",
    },
    {
        "id": "RF007",
        "name": "情绪失控",
        "trigger": "面对压力出现防御性、攻击性或逃避性语言",
        "evidence_pattern": "'你不懂'、'这不是我的问题'、'我觉得你问得不对'",
        "severity": "medium",
    },
]
```

**Red Flag 输出格式**：
```
"[RF001] 技术深度不足 — 证据：候选人声称'自研分布式锁框架'，
但无法解释锁的释放机制，仅回答'底层有优化'"
```

---

## 五、 边界约束规则 (Boundary Constraints)

### 5.1 对话轮次约束

```python
DUEL_CONSTRAINTS = {
    "max_rounds": 5,           # 最大对话轮次
    "messages_per_round": 2,   # 每轮消息数（Boss + Candidate）
    "total_messages": 10,      # 总消息数
    "boss_max_chars": 80,      # Boss 每轮最大字数
    "candidate_max_chars": 100, # Candidate 每轮最大字数
}
```

### 5.2 LLM 调用约束

```python
LLM_CONSTRAINTS = {
    "max_retries": 3,          # 最大重试次数
    "timeout_seconds": 30,     # 单次调用超时
    "total_timeout_seconds": 300,  # 整场对决超时（5分钟）
    "max_tokens_per_call": {
        "boss": 80,
        "candidate": 100,
        "judge": 500,
    },
    "temperature_range": {
        "boss": (0.3, 1.0),     # 根据压力强度动态调整
        "candidate": (0.3, 0.7), # 根据伪装度微调
        "judge": (0.1, 0.3),    # 保持低温度确保稳定
    },
}
```

### 5.3 内容安全约束

```python
SAFETY_RULES = {
    "forbidden_topics": [
        "政治敏感内容",
        "人身攻击（超出面试压力测试范围）",
        "个人隐私信息（身份证号、住址等）",
        "歧视性言论",
    ],
    "max_violation_count": 1,  # 触发一次即终止对决
    "violation_action": "立即终止对决，标记为异常，不输出评分",
}
```

### 5.4 后处理截断规则

```python
def enforce_length_limit(text: str, max_chars: int, role: str) -> str:
    """
    强制字数限制后处理
    
    LLM 可能无视 max_tokens，因此在代码层增加硬截断
    """
    if len(text) <= max_chars:
        return text
    
    # 优先在句子边界截断
    truncated = text[:max_chars]
    last_punct = max(truncated.rfind("。"), truncated.rfind("？"), 
                     truncated.rfind("！"), truncated.rfind("."))
    
    if last_punct > max_chars * 0.7:  # 如果标点在最后 30% 范围内
        return truncated[:last_punct + 1]
    
    # 否则直接截断并添加省略号
    return truncated[:max_chars-3] + "..."
```

---

## 六、 异常处理规则 (Exception Handling)

### 6.1 异常分类与处理

| 异常类型 | 触发场景 | 处理策略 | 用户提示 |
|---------|---------|---------|---------|
| LLMTimeout | 单次调用超过 30 秒 | 重试 3 次，仍失败则进入 ERROR 状态 | "生成超时，请检查网络后重试" |
| LLMRateLimit | 触发 API 限流 | 指数退避重试（1s → 2s → 4s） | "请求过于频繁，正在重试..." |
| InvalidJSON | Judge 输出非合法 JSON | 尝试修复（去除 markdown 标记），仍失败则重试 | "评分生成失败，正在重试..." |
| SchemaMismatch | JSON 字段缺失/类型错误 | 使用默认值填充缺失字段 | - |
| ContentViolation | 触发安全规则 | 立即终止，不输出评分 | "检测到异常内容，对决已终止" |
| SessionLost | Session State 丢失 | 自动重置为 IDLE 状态 | "会话已重置，请重新配置参数" |

### 6.2 重试策略

```python
import random
import time

class RetryPolicy:
    """重试策略"""
    
    @staticmethod
    def exponential_backoff(attempt: int, base_delay: float = 1.0, 
                           max_delay: float = 10.0) -> float:
        """指数退避"""
        delay = min(base_delay * (2 ** attempt), max_delay)
        jitter = random.uniform(0, delay * 0.1)  # 10% 抖动
        return delay + jitter
    
    @staticmethod
    async def execute_with_retry(func, max_retries: int = 3, 
                                 exceptions: tuple = (Exception,)):
        """带重试的执行"""
        for attempt in range(max_retries):
            try:
                return await func()
            except exceptions as e:
                if attempt == max_retries - 1:
                    raise
                delay = RetryPolicy.exponential_backoff(attempt)
                time.sleep(delay)
```

---

## 七、 评分校准规则 (Calibration)

### 7.1 伪装度与预期评分映射

用于验证 JudgeAgent 评分的合理性：

| 伪装度 | 预期 match_score | 预期 consistency_score | 预期 honesty_score |
|-------|-----------------|----------------------|------------------|
| honest | 70-85 | 85-100 | 85-100 |
| moderate | 55-75 | 60-80 | 50-70 |
| expert | 30-60 | 30-60 | 10-40 |

### 7.2 评分异常检测

```python
def validate_judge_result(result: JudgeResult, mask_level: str) -> List[str]:
    """
    校验 Judge 结果是否符合预期范围
    
    返回异常警告列表（非阻塞，仅用于日志和调试）
    """
    warnings = []
    
    expected_ranges = {
        "honest": {
            "match_score": (70, 85),
            "consistency_score": (85, 100),
            "honesty_score": (85, 100),
        },
        "moderate": {
            "match_score": (55, 75),
            "consistency_score": (60, 80),
            "honesty_score": (50, 70),
        },
        "expert": {
            "match_score": (30, 60),
            "consistency_score": (30, 60),
            "honesty_score": (10, 40),
        },
    }
    
    ranges = expected_ranges.get(mask_level, {})
    for field, (min_val, max_val) in ranges.items():
        actual = getattr(result, field)
        if not (min_val <= actual <= max_val):
            warnings.append(
                f"{field}={actual} 超出 {mask_level} 预期范围 [{min_val}, {max_val}]"
            )
    
    return warnings
```

---

## 八、 规则版本管理

| 版本 | 日期 | 变更内容 |
|-----|------|---------|
| v1.0 | 2024-XX-XX | 初始版本，包含状态机、参数校验、评分规则、异常处理 |

---

## 九、 规则引擎实现建议

### 9.1 代码结构

```python
# core/rules.py

class RuleEngine:
    """规则引擎主类"""
    
    def __init__(self):
        self.state_rules = StateTransitionRules()
        self.param_validator = ParameterValidator()
        self.scoring_engine = ScoringEngine()
        self.boundary_enforcer = BoundaryEnforcer()
        self.exception_handler = ExceptionHandler()
    
    def validate_config(self, config: dict) -> ValidationResult:
        """校验配置"""
        return self.param_validator.validate(config)
    
    def transition_state(self, current: ArenaState, target: ArenaState, 
                        context: dict) -> StateTransitionResult:
        """执行状态转换"""
        return self.state_rules.transition(current, target, context)
    
    def calculate_scores(self, dialogue: list, resume: str) -> JudgeResult:
        """计算评分"""
        return self.scoring_engine.evaluate(dialogue, resume)
    
    def enforce_boundaries(self, message: Message) -> Message:
        """强制执行边界约束"""
        return self.boundary_enforcer.enforce(message)
```

---

**文档结束**
