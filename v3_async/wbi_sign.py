"""
WBI 签名模块。
B站对部分 API 增加了签名验证，本模块负责自动生成合法的 w_rid 签名。
"""

import hashlib
import urllib.parse
import time
import re
from typing import Dict


class WBISigner:
    """
    WBI 签名生成器。

    原理：
    1. 从 B站 nav 接口获取 wbi_img_url 和 wbi_sub_url，提取其中的 key
    2. 对请求参数按 key 排序，拼接成查询字符串
    3. 将排序后的字符串 + 混合密钥 + 当前时间戳(wts) 计算 MD5
    4. 在请求参数中附加 w_rid 和 wts
    """

    # nav 接口，用于获取 WBI 密钥
    NAV_URL = "https://api.bilibili.com/x/web-interface/nav"

    # 混淆字符表（B站对密钥混合的额外处理，会定期调整）
    # 这是当前版本的映射表，如失效需要更新
    MIXIN_KEY_ENC_TAB = [
        46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
        27, 43, 5, 49, 33, 11, 24, 28, 13, 40, 37, 55, 6, 16, 22, 57
    ]

    def __init__(self, img_key: str = None, sub_key: str = None):
        self.img_key = img_key
        self.sub_key = sub_key

    def _get_mixin_key(self, raw_key: str) -> str:
        """
        对原始密钥进行混淆处理，得到混合密钥。
        B站使用固定的索引表重新排列字符。
        """
        result = ""
        for i in self.MIXIN_KEY_ENC_TAB:
            if i < len(raw_key):
                result += raw_key[i]
        return result[:32]

    def _extract_key(self, url: str) -> str:
        """从 wbi_img_url / wbi_sub_url 中提取 key 部分"""
        # URL 格式如: https://i0.hdslb.com/bfs/wbi/xxxxxx.png
        # 提取文件名部分（不含扩展名），通常是 32 位 hex
        match = re.search(r'/([a-f0-9]{32,})\.png', url)
        if match:
            return match.group(1)
        return ""

    def fetch_keys(self, session=None) -> bool:
        """
        从 nav 接口获取最新的 WBI 密钥。
        传入 aiohttp session 或 requests session，也可自行请求后传入。

        返回是否成功获取密钥。
        """
        import requests
        try:
            resp = requests.get(self.NAV_URL, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": "https://www.bilibili.com",
            }, timeout=10)
            data = resp.json()

            # nav 接口即使未登录（code=-101）也会返回 wbi_img
            wbi = data.get("data", {}).get("wbi_img", {})
            img_url = wbi.get("img_url", "")
            sub_url = wbi.get("sub_url", "")

            if not img_url or not sub_url:
                print(f"[WBI] nav 接口未返回密钥: {data}")
                return False

            self.img_key = self._extract_key(img_url)
            self.sub_key = self._extract_key(sub_url)

            print(f"[WBI] 密钥获取成功: img_key={self.img_key[:8]}..., sub_key={self.sub_key[:8]}...")
            return True

        except Exception as e:
            print(f"[WBI] 获取密钥失败: {e}")
            return False

    async def fetch_keys_async(self, session) -> bool:
        """异步版本：从 nav 接口获取密钥

        注意：即使未登录（code=-101），nav 接口也会返回 wbi_img 数据，
        所以我们不检查 code，直接提取 wbi_img。
        """
        try:
            async with session.get(self.NAV_URL) as resp:
                data = await resp.json()

                # nav 接口即使未登录也会返回 wbi_img，不检查 code
                wbi = data.get("data", {}).get("wbi_img", {})
                img_url = wbi.get("img_url", "")
                sub_url = wbi.get("sub_url", "")

                if not img_url or not sub_url:
                    print(f"[WBI] nav 接口未返回密钥: {data}")
                    return False

                self.img_key = self._extract_key(img_url)
                self.sub_key = self._extract_key(sub_url)

                print(f"[WBI] 密钥获取成功: img_key={self.img_key[:8]}..., sub_key={self.sub_key[:8]}...")
                return True

        except Exception as e:
            print(f"[WBI] 获取密钥失败: {e}")
            return False

    def encode(self, params: Dict[str, str]) -> Dict[str, str]:
        """
        对请求参数进行 WBI 签名，返回附加了 w_rid 和 wts 的新参数字典。

        参数:
            params: 原始请求参数（不含 w_rid 和 wts）

        返回:
            添加了 w_rid 和 wts 的参数字典
        """
        if not self.img_key or not self.sub_key:
            raise RuntimeError("WBI 密钥未初始化，请先调用 fetch_keys()")

        # 1. 复制参数，避免修改原字典
        signed = dict(params)

        # 2. 移除值为空的参数
        signed = {k: v for k, v in signed.items() if v not in (None, "")}

        # 3. 添加时间戳 wts（秒级）
        signed["wts"] = str(int(time.time()))

        # 4. 按参数名排序
        sorted_items = sorted(signed.items(), key=lambda x: x[0])

        # 5. 拼接成查询字符串
        query = urllib.parse.urlencode(sorted_items)

        # 6. 生成混合密钥
        mixin = self._get_mixin_key(self.img_key + self.sub_key)

        # 7. 计算 MD5
        w_rid = hashlib.md5((query + mixin).encode("utf-8")).hexdigest()

        # 8. 附加到参数
        signed["w_rid"] = w_rid

        return signed

    def __repr__(self):
        return f"<WBISigner img_key={self.img_key[:8] if self.img_key else None}... " \
               f"sub_key={self.sub_key[:8] if self.sub_key else None}...>"


# ============ 测试用例 ============
if __name__ == "__main__":
    import sys
    import io
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    signer = WBISigner()
    ok = signer.fetch_keys()
    if ok:
        # 测试签名一个排行榜请求
        params = {"rid": "0", "day": "3", "type": "all"}
        signed = signer.encode(params)
        print(f"\n原始参数: {params}")
        print(f"签名后:   {signed}")
        print(f"w_rid:    {signed['w_rid']}")
        print(f"wts:      {signed['wts']}")

        # 验证：用签名后的参数请求排行榜
        import requests
        url = "https://api.bilibili.com/x/web-interface/ranking/v2"
        resp = requests.get(url, params=signed, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.bilibili.com",
        }, timeout=10)
        data = resp.json()
        print(f"\nAPI 返回 code: {data.get('code')} ({data.get('message', 'OK')})")
        if data.get("code") == 0:
            print(f"数据条数: {len(data['data']['list'])}")
        else:
            print(f"错误详情: {data}")
    else:
        print("密钥获取失败，无法测试签名")
