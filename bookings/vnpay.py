import hashlib
import hmac
import urllib.parse

class VNPay:
    def __init__(self):
        self.request_data = {}
        self.response_data = {}

    def get_payment_url(self, vnpay_payment_url, secret_key):
        inputData = sorted(self.request_data.items())
        
        # VNPAY 2.1.0 requires signature to be generated from URL-encoded query string parameters
        query_params = []
        for key, val in inputData:
            if val is not None and val != "":
                query_params.append(f"{key}={urllib.parse.quote_plus(str(val))}")
        query_string = "&".join(query_params)

        # Generate signature using HMAC-SHA512 on the URL-encoded query string
        hashValue = hmac.new(secret_key.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha512).hexdigest()
        return vnpay_payment_url + "?" + query_string + "&vnp_SecureHash=" + hashValue

    def validate_response(self, secret_key):
        vnp_SecureHash = self.response_data.get('vnp_SecureHash')
        if not vnp_SecureHash:
            return False
            
        # Extract and sort only vnp_ parameters (except signature fields)
        inputData = {
            k: v for k, v in self.response_data.items() 
            if k.startswith('vnp_') and k not in ['vnp_SecureHash', 'vnp_SecureHashType']
        }
        
        sorted_params = sorted(inputData.items())
        
        # Verify signature using URL-encoded response values
        hash_params = []
        for key, val in sorted_params:
            if val is not None and val != "":
                hash_params.append(f"{key}={urllib.parse.quote_plus(str(val))}")
        hash_data = "&".join(hash_params)
        
        # Verify HMAC-SHA512 checksum on URL-encoded hash_data
        hashValue = hmac.new(secret_key.encode('utf-8'), hash_data.encode('utf-8'), hashlib.sha512).hexdigest()
        return hmac.compare_digest(hashValue.lower(), vnp_SecureHash.lower())

