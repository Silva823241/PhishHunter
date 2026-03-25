import pytest
from app import calculate_score


def test_legitimate_email():
    """测试完全正常的邮件，得分应该为0"""
    score, logs = calculate_score(
        sender="service@paypal.com",
        url="https://www.paypal.com/login",
        subject="Your monthly statement",
        body="Here is your statement for this month."
    )
    assert score == 0
    assert len(logs) == 0

def test_invalid_sender_format():
    """测试发件人格式错误，触发基础格式校验规则 (+30)"""
    score, logs = calculate_score(
        sender="not-an-email",
        url="",
        subject="Hello",
        body="Test body"
    )
    assert score >= 30
    assert "Sender email format is invalid." in logs

def test_domain_impersonation():
    """测试同形异义词攻击，把paypa1伪造成paypal (+45)"""
    score, logs = calculate_score(
        sender="service@paypa1.com",
        url="",
        subject="Alert",
        body="Test"
    )
    assert score >= 45
    """检查日志中是否正确指出了伪造的品牌"""
    assert any("impersonates 'paypal'" in log for log in logs)

def test_url_with_ip_address():
    """测试URL中包含原始IP地址 (+50)"""
    score, logs = calculate_score(
        sender="admin@company.com",
        url="http://192.168.1.50/login",
        subject="Login Required",
        body="Please login."
    )
    assert score >= 50
    assert "URL uses an IP address instead of a domain name." in logs

def test_url_with_at_symbol():
    """测试URL中包含@符号的混淆攻击 (+30)"""
    score, logs = calculate_score(
        sender="admin@company.com",
        url="https://www.google.com@evil.com",
        subject="Check this",
        body="Link inside"
    )
    assert score >= 30
    assert "URL contains '@' symbol, possibly to hide the true destination." in logs

def test_urgent_language_detection():
    """测试正文/标题中的紧急或操纵性词汇 (+15分)"""
    score, logs = calculate_score(
        sender="admin@company.com",
        url="",
        subject="URGENT: Verify your account immediately",
        body="Your account will be suspended."
    )
    assert score >= 15
    # 检查正则匹配是否抓取到了 'urgent' 或 'immediately'
    assert any("urgency language pattern" in log for log in logs)

def test_score_cap():
    """测试得分上限：即使触发多项规则，总分也不应超过 100"""
    score, _ = calculate_score(
        sender="service@paypa1.com",
        url="http://192.168.1.50/login",
        subject="Urgent: lock account",
        body="Verify your credential immediately"
    )
    assert score == 100