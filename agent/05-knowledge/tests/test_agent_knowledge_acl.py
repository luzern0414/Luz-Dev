"""知识库权限与生命周期：检索时过滤（门店、角色、有效期、审核、下线）、缓存按权限隔离、分数不泄露不可见文档、版本回滚、引用核对、命中测试与未命中回流。"""
from __future__ import annotations

from agent_core import Citation
from agent_knowledge import InMemoryBM25Retriever, KnowledgeService, Principal

REFUND = "退款规则：订单发货前可以申请全额退款。发货后需要寄回商品，核验后原路退回。"
SALARY = "绩效核算规则：店长提成按月销售额阶梯计算，阶梯比例仅店长和财务可见。退款订单不计入销售额。"
STAFF = Principal("t1", frozenset({"s1"}), frozenset({"clerk"}))
MANAGER = Principal("t1", frozenset({"s1"}), frozenset({"manager"}))
OTHER_STORE = Principal("t1", frozenset({"s2"}), frozenset({"clerk"}))


def build(**kw):
    kb = InMemoryBM25Retriever(**kw)
    kb.add_document("t1", "refund", "售后 › 退款", REFUND, reviewed_by="admin")
    kb.add_document("t1", "salary", "绩效 › 提成", SALARY, acl_roles=("manager", "finance"), reviewed_by="admin")
    kb.add_document("t1", "s1_menu", "门店 › 一店活动", "一店活动：本月退款订单享受会员折扣。", store_ids=("s1",), reviewed_by="admin")
    return kb


def docs(kb, query, principal, now=None):
    return {c.doc_id for c in kb.search("t1", query, principal=principal, now=now)}


def test_documents_are_invisible_until_reviewed():
    kb = InMemoryBM25Retriever()
    kb.add_document("t1", "refund", "售后 › 退款", REFUND)
    assert kb.search("t1", "退款规则", principal=STAFF) == []
    assert kb.review_document("t1", "refund", "admin") > 0
    assert docs(kb, "退款规则", STAFF) == {"refund"}


def test_role_and_store_filters_apply_inside_the_search():
    kb = build()
    assert "salary" not in docs(kb, "退款 提成 阶梯 销售额", STAFF)
    assert "salary" in docs(kb, "退款 提成 阶梯 销售额", MANAGER)
    assert "s1_menu" in docs(kb, "退款订单 会员折扣", STAFF)
    assert "s1_menu" not in docs(kb, "退款订单 会员折扣", OTHER_STORE)
    assert docs(kb, "退款 提成 会员折扣", None) == {"refund"}                      # 没有 principal：只看不限门店不限角色的内容


def test_other_tenants_never_match():
    kb = build()
    assert kb.search("t2", "退款规则", principal=Principal("t2")) == []
    assert kb.search("t1", "退款规则", principal=Principal("t2", frozenset({"s1"}), frozenset({"manager"}))) == []   # 租户与 principal 不一致


def test_validity_window_is_enforced():
    kb = InMemoryBM25Retriever()
    kb.add_document("t1", "promo", "活动 › 国庆", "国庆活动：满减。", valid_from="2026-10-01T00:00:00Z", valid_to="2026-10-08T00:00:00Z", reviewed_by="a")
    assert docs(kb, "国庆活动", STAFF, "2026-09-30T00:00:00Z") == set()
    assert docs(kb, "国庆活动", STAFF, "2026-10-03T00:00:00Z") == {"promo"}
    assert docs(kb, "国庆活动", STAFF, "2026-10-09T00:00:00Z") == set()


def test_scores_do_not_reveal_hidden_documents():
    visible_only = InMemoryBM25Retriever()
    visible_only.add_document("t1", "refund", "售后 › 退款", REFUND, reviewed_by="a")
    with_hidden = InMemoryBM25Retriever()
    with_hidden.add_document("t1", "refund", "售后 › 退款", REFUND, reviewed_by="a")
    for i in range(5):
        with_hidden.add_document("t1", f"secret{i}", "机密", "退款规则 退款规则 提成 阶梯 退款", acl_roles=("finance",), reviewed_by="a")
    a = visible_only.search("t1", "退款规则", principal=STAFF)
    b = with_hidden.search("t1", "退款规则", principal=STAFF)
    assert [(c.doc_id, c.score) for c in a] == [(c.doc_id, c.score) for c in b]    # 词频统计只在可见集合上做


def test_unpublish_takes_effect_immediately_and_cache_is_per_permission():
    kb = build()
    svc = KnowledgeService(kb, min_score=0.05, clock=lambda: 0.0)
    manager_view = svc.retrieve("t1", "提成 阶梯 销售额", principal=MANAGER)
    assert manager_view.hit and any(c.doc_id == "salary" for c in manager_view.chunks)
    clerk_view = svc.retrieve("t1", "提成 阶梯 销售额", principal=STAFF)           # 同一问题：店员不能拿到店长的缓存
    assert not any(c.doc_id == "salary" for c in clerk_view.chunks)
    kb.unpublish_document("t1", "salary")
    svc.invalidate()                                                                  # 文档变更清缓存（底座 §9 规则 11）
    assert not any(c.doc_id == "salary" for c in svc.retrieve("t1", "提成 阶梯 销售额", principal=MANAGER).chunks)


def test_new_version_replaces_old_and_rollback_restores_it():
    kb = InMemoryBM25Retriever()
    kb.add_document("t1", "refund", "售后 › 退款", "退款规则：七天内可退。", reviewed_by="a")
    kb.add_document("t1", "refund", "售后 › 退款", "退款规则：三天内可退。", reviewed_by="a")
    assert "三天" in kb.search("t1", "退款规则", principal=STAFF)[0].text
    kb.rollback_document("t1", "refund", 1)
    hit = kb.search("t1", "退款规则", principal=STAFF)[0]
    assert "七天" in hit.text and hit.version == 1


def test_citations_must_exist_in_this_turn_and_carry_the_version():
    kb = build()
    svc = KnowledgeService(kb, min_score=0.05)
    ctx = svc.retrieve("t1", "退款规则", principal=STAFF)
    cites = svc.citations(ctx)
    assert cites and all(c.version == 1 for c in cites)
    assert svc.verify_citations(cites, ctx) == []
    fake = Citation(doc_id="salary", chunk_id="salary#0", title_path="绩效", version=1)           # 模型编的、或来自别人权限的引用
    stale = Citation(doc_id=cites[0].doc_id, chunk_id=cites[0].chunk_id, title_path="x", version=9)
    assert svc.verify_citations([fake, stale], ctx) == [fake, stale]


def test_no_answer_threshold_hit_test_and_miss_log():
    kb = build()
    svc = KnowledgeService(kb, min_score=0.35)
    assert svc.retrieve("t1", "今天天气怎么样", principal=STAFF).hit is False
    assert svc.misses[("t1", "今天天气怎么样")] == 1                                     # 未命中记下来，回流到评测集与文档补充
    report = svc.hit_test("t1", [{"query": "退款规则 发货前", "expect_docs": ["refund"]},
                                 {"query": "火星基地怎么走", "expect_docs": []},
                                 {"query": "提成 阶梯", "expect_docs": ["salary"]}], principal=STAFF)
    by_query = {r["query"]: r["passed"] for r in report["results"]}
    assert by_query["退款规则 发货前"] and by_query["火星基地怎么走"] and not by_query["提成 阶梯"]     # 店员本就不该命中店长文档
    assert report["total"] == 3 and report["passed"] == 2
