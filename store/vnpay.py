import hashlib
import hmac
import urllib.parse
from datetime import datetime


class VNPay:
    def __init__(self, vnp_tmn_code, vnp_hash_secret, vnp_url, vnp_return_url):
        self.vnp_tmn_code = vnp_tmn_code
        self.vnp_hash_secret = vnp_hash_secret
        self.vnp_url = vnp_url
        self.vnp_return_url = vnp_return_url

    def create_payment_url(self, order_id, amount, order_desc, ip_addr):
        """Tạo URL thanh toán VNPay"""
        vnp_params = {
            'vnp_Version': '2.1.0',
            'vnp_Command': 'pay',
            'vnp_TmnCode': self.vnp_tmn_code,
            'vnp_Amount': int(amount * 100),
            'vnp_CurrCode': 'VND',
            'vnp_TxnRef': str(order_id),
            'vnp_OrderInfo': order_desc,
            'vnp_OrderType': 'other',
            'vnp_Locale': 'vn',
            'vnp_ReturnUrl': self.vnp_return_url,
            'vnp_IpAddr': ip_addr,
            'vnp_CreateDate': datetime.now().strftime('%Y%m%d%H%M%S')
        }

        # Sắp xếp theo alphabet và build query string
        sorted_params = sorted(vnp_params.items())
        query_string = '&'.join([f"{key}={urllib.parse.quote_plus(str(val))}" for key, val in sorted_params])

        # Tạo hash
        secure_hash = self._generate_hash(query_string)
        payment_url = f"{self.vnp_url}?{query_string}&vnp_SecureHash={secure_hash}"

        return payment_url

    def validate_response(self, query_params):
        """Xác thực response từ VNPay"""
        # Lấy hash từ VNPay
        vnp_secure_hash = query_params.pop('vnp_SecureHash', None)
        if not vnp_secure_hash:
            return False

        # Loại bỏ vnp_SecureHashType nếu có
        query_params.pop('vnp_SecureHashType', None)

        # Sắp xếp params
        sorted_params = sorted(query_params.items())
        query_string = '&'.join([f"{key}={val}" for key, val in sorted_params])

        # Tính hash
        calculated_hash = self._generate_hash(query_string)

        return calculated_hash == vnp_secure_hash

    def _generate_hash(self, data):
        """Tạo HMAC SHA512 hash"""
        return hmac.new(
            self.vnp_hash_secret.encode('utf-8'),
            data.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()