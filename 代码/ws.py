# -*- coding: utf-8 -*-
"""
极简 WebSocket 客户端（仅用于本地 CDP，ws://127.0.0.1:62000）
不依赖第三方库：socket + 手写握手 + 帧编解码
"""
import socket
import base64
import os
import json
import struct


class WS:
    def __init__(self, host="127.0.0.1", port=62000, path="/", timeout=5.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        # 关掉 Nagle：touchStart/touchEnd 都是几十字节的小包，Nagle 会把它们攒着等 ACK，
        # 一次点击平白多几十到几百毫秒。CDP 是请求-响应模式，不需要 Nagle 合并。
        try:
            self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except Exception:
            pass
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            "GET %s HTTP/1.1\r\n"
            "Host: %s:%d\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n" % (path, host, port, key)
        )
        self.sock.sendall(req.encode())
        # 读完握手响应头
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("握手失败")
            buf += chunk
        if b"101" not in buf.split(b"\r\n")[0]:
            raise ConnectionError("握手未升级: %r" % buf[:120])
        self._rest = buf.split(b"\r\n\r\n", 1)[1]
        self._id = 0

    # ---------- 帧 ----------
    def _send_frame(self, payload, opcode=1):
        data = payload if isinstance(payload, bytes) else payload.encode()
        n = len(data)
        head = bytearray([0x80 | opcode])
        if n < 126:
            head.append(0x80 | n)
        elif n < 65536:
            head.append(0x80 | 126)
            head += struct.pack(">H", n)
        else:
            head.append(0x80 | 127)
            head += struct.pack(">Q", n)
        mask = os.urandom(4)
        head += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(bytes(head) + masked)

    def _recv_exact(self, n):
        out = self._rest[:n]
        self._rest = self._rest[n:]
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise ConnectionError("连接已断")
            out += chunk
        return out

    def _recv_frame(self):
        b1, b2 = self._recv_exact(2)
        opcode = b1 & 0x0F
        masked = b2 & 0x80
        ln = b2 & 0x7F
        if ln == 126:
            ln = struct.unpack(">H", self._recv_exact(2))[0]
        elif ln == 127:
            ln = struct.unpack(">Q", self._recv_exact(8))[0]
        mask = self._recv_exact(4) if masked else None
        data = self._recv_exact(ln)
        if mask:
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        return opcode, data

    # ---------- 高层 ----------
    def send_json(self, obj):
        self._send_frame(json.dumps(obj))

    def recv_json(self, want_id=None, timeout=5.0):
        """收到 want_id 匹配的响应就返回（跳过事件推送）"""
        self.sock.settimeout(timeout)
        while True:
            op, data = self._recv_frame()
            if op == 8:
                raise ConnectionError("服务端关闭")
            if op not in (1, 2):
                continue
            try:
                msg = json.loads(data.decode("utf-8", "replace"))
            except Exception:
                continue
            if want_id is None or msg.get("id") == want_id:
                return msg

    def call(self, method, params=None, timeout=5.0):
        self._id += 1
        mid = self._id
        self.send_json({"id": mid, "method": method, "params": params or {}})
        return self.recv_json(want_id=mid, timeout=timeout)

    def close(self):
        try:
            self._send_frame(b"", opcode=8)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass
