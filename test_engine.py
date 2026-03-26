from app import calculate_score

#Arrange, Act, Assert 测试遵循了标准的AAA原则
def test_legitimate_email():
    """Test a perfectly legitimate email 测试完全正常的邮件，得分应为 0"""
    result = calculate_score(
        sender="test@company.com",
        url="https://company.com",
        subject="test",
        body="test"
    )
    assert result['score'] == 0
    assert len(result['rules']) == 0

def test_rule1_free_provider():
    """Rule 1：Free Email Providers 免费公共邮箱检测"""
    result = calculate_score(
        sender="test@gmail.com",
        url="https://company.com",
        subject="test",
        body="test"
    )
    assert result['score'] == 15
    assert any("free public email provider" in rule for rule in result['rules'])

def test_rule2_generic_greetings():
    """Rule 2：Generic Greetings 泛化称呼检测"""
    result = calculate_score(
        sender="test@company.com",
        url="https://company.com",
        subject="test",
        body="dear customer"
    )
    assert result['score'] == 15
    assert any("Generic greeting detected" in rule for rule in result['rules'])

def test_rule3_urgency_threat():
    """Rule 3：Urgency & Threat 紧迫感与威胁"""
    result = calculate_score(
        sender="test@company.com",
        url="https://company.com",
        subject="test",
        body="urgent"
    )
    assert result['score'] == 20
    assert any("High urgency" in rule for rule in result['rules'])

def test_rule4_financial_request():
    """Rule 4：Financial/Sensitive Request 财务与敏感信息索要"""
    result = calculate_score(
        sender="test@company.com",
        url="https://company.com",
        subject="test",
        body="invoice"
    )
    assert result['score'] == 15
    assert any("requests for payment" in rule for rule in result['rules'])

def test_rule5_suspicious_hyphenated_domain():
    """Rule 5: Suspicious Hyphenated Domains 高危组合域名检测"""
    result = calculate_score(
        sender="test@secure-test.com",
        url="https://secure-test.com",
        subject="test",
        body="test"
    )
    assert result['score'] == 40 
    assert any("high-risk hyphenated keywords" in rule for rule in result['rules'])

def test_rule6_url_shortener():
    """Rule 6: URL Shorteners 短链接滥用 """
    result = calculate_score(
        sender="test@company.com",
        url="https://bit.ly/test",
        subject="test",
        body="test"
    )
    assert result['score'] == 25
    assert any("URL shortener detected" in rule for rule in result['rules'])

def test_rule7_domain_mismatch():
    """Rule 7：Domain Mismatch 域名不匹配"""
    result = calculate_score(
        sender="test@companya.com",
        url="https://companyb.com",
        subject="test",
        body="test"
    )
    assert result['score'] == 25
    assert any("Domain Mismatch" in rule for rule in result['rules'])

def test_rule8_bec_ceo_fraud():
    """Rule 8：BEC / CEO Fraud 商业电子邮件妥协/CEO欺诈 """
    result = calculate_score(
        sender="test@company.com",
        url="",
        subject="test",
        body="urgent wire transfer"
    )
    assert result['score'] == 70
    assert any("CRITICAL: BEC Alert" in rule for rule in result['rules'])

def test_score_cap():
    """Maximum test score 触发极多规则，总分必需为100"""
    result = calculate_score(
        sender="test@secure-test.com",
        url="https://update-account.com",
        subject="test",
        body="dear customer urgent invoice"
    )
    assert result['score'] == 100