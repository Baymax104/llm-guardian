from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        CREATE TABLE IF NOT EXISTS "call_log" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL /* ID */,
    "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 创建时间 */,
    "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 更新时间 */,
    "proxy_id" INT NOT NULL /* 代理 ID（名称快照冗余，删除后保留） */,
    "proxy_name" VARCHAR(50) NOT NULL /* 代理名称快照 */,
    "api_key_id" INT /* 调用所用 API Key ID */,
    "stream" INT NOT NULL DEFAULT 0 /* 是否流式请求 */,
    "outcome" VARCHAR(20) NOT NULL /* 调用结果 */,
    "blocked_rule_id" INT /* 首条违规规则 ID（拦截时） */,
    "blocked_rule_name" VARCHAR(64) /* 首条违规规则名称快照 */,
    "duration_ms" INT NOT NULL /* 耗时（毫秒） */,
    "error_message" VARCHAR(200) /* 上游错误摘要（仅 upstream_error） */,
    "user_id" INT NOT NULL REFERENCES "user" ("id") ON DELETE CASCADE
) /* 代理调用明细：网关链路埋点落库，仅记元数据不存消息体。 */;
CREATE INDEX IF NOT EXISTS "idx_call_log_user_id_1eee01" ON "call_log" ("user_id", "created_at")"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        DROP TABLE IF EXISTS "call_log";
    """


MODELS_STATE = (
    "eJztXflvnEgW/lda/VNG8oy5j9FqJTvJ7HhzOEqc3dXEUYujaDOmoaeBJNbI//vWKxooTg"
    "MNDZ3wy4xT1KPhq+u97x38vdx4JnL8Xy629vLXxd9LV9sg/AfdfLZYattt2ggNgaY7pJ+2"
    "76D7wU4zAtxkaY6PcJOJfGNnbwPbc3GrGzoONHoG7mi767QpdO2/QrQKvDUK7tAOX/j0GT"
    "fbrom+IT/+5/Z+ZdnIMTMPaZvw26R9FTxsSduVG/xGOsKv6SvDc8KNm3bePgR3npv0tt0A"
    "WtfIRTstQHD7YBfC48PT7V8yfqPoSdMu0SNSMiaytNAJqNfNYLC8erEsx8DwXMAPP41PXn"
    "ANv/IzxwqyoPCSoOAu5EmSFvkxer303SNB8itvb5aP5LoWaFEPAmOKm7FD8LIrLSji9wJf"
    "CewNKgcxK5kD09yL/hL/kYc2BrIO27ghBTedUPXo3oYix+r4v7jfbSiJlnQbqqIlNMQcv5"
    "l57ToP++GsAfjm6s3LDzcXb97BnTe+/5dDgLu4eQlXONL6kGt9Jv0E7R5eJNHCSW6y+O/V"
    "ze8L+Ofij+u3Lwmunh+sd+QX0343fyzhmbQw8Fau93WlmdTMi1tjuHDPdLjDrdlxuLOSUx"
    "tuSbIEGGid+YGHe//w6WhvteCuOM7P77Rd+RjH/XOji8HqZzwb7o0X765uQwX3wgvYUpqO"
    "4kb7tnKQu8av8OuCZZiaYfzPxfvnv1+8f4Z75cbm7f4SF117zMC5waeSV3LOAKAv3XBDQL"
    "3CT6W5BiqAm0qPDC/GVrdkvE4MgSNrRoW/TbELzlIDlPPzP8VYyiPsh5uNtntoM2cpkUnh"
    "KusK3osEZOhdcBUbzV+xZv6KxfkbaGu/DbRx/ylsB5LCyACqjEbdDkD/tO4pTQoadM24/6"
    "rtzFXhisd5VX2LlzbcJt+iudqaQAUvCW+Q6uKv0MOyXEuHK08p6qv7faenlPUlzGHEY+gF"
    "Bp+qIpnbisFAi8gpuEU34LQVNPE2tCwWq1uiyFkgxeD5LysSgj6qFveXOB4PpII0HfpYJp"
    "HS4QRnEOxGikxWjVimwomGiNtlldfi+0s6x96GPMNw+WlxUg8+Gz6z4TMbPrPhMxs+nYa7"
    "YPiQ/7fQdOL+Q2k6LZavwJhwUlhMN7WxkdZYozTmdca9ntAUyH33fnDsesRkz3b6fLYsRo"
    "lPacEyTegpkhboo3IyrCVZ4OGqbMUnP5YycDsPdxN50Clwf5CVTLizxCPSR+1kQAlNLCih"
    "2oQSClaq5t/j7arlwGWlxl8HGG0VtDCGpbWnLghzTdYEV70muMKaCH20W7XSuyiJp5Wvwa"
    "HlBIaAimjV9nhaWcGGyiJbhPU3b4fstYvtmgLDkkNzbwR93N/mVFB9jOdL3JrudTvta6L0"
    "09MIvzR+VRREy/riw/OLFy+XjyNZo6FpB6+99bLMHo2vndVapNBr5ey7DelA+pRT3wFS8s"
    "i4X/4aftDQKb2CJ2AQ+mVXvC3MODuekyU98FvizekLcpafZ6Ouw/ZxNht1P6aWPxt1P9Rw"
    "F4y6SapdjU2SVCc47maZxa+tYUzLHM0NsFzWA3iolTyAzRVpCi2ATSVGhlXkVGzoKgwQ2p"
    "IGpLQoi02tgYFhPRF3YDmwGScrbwDIVrf5ynJKE+8Vp1R7r+Bac2d2xZQ9vgO7AbIHua/Z"
    "Zm7BGq9gHtbJh1w8DelhkRecKDbhW0SxmnCBa7mNILK3mp/8qcDRDv6f2dJTi9Ox+iYxwG"
    "MBmzXO0Y91sC3+BWwZ22XnfyWMBbmjocmUnlWCAbQrUgVaL34GrKxIGF3B3Pg/jQUxfjc/"
    "WGm7siCLf3+4flsFcVYuh/BHF7/9J9M2grOFY/vB5wZ478HsxRShNwaRN8iOKzc8xWrwAz"
    "wyVke8/J+9ufhffmd4/vr6Mm9OwA0uq2a57pklSkPdGOQEpzYIlikk7gYMPygUUsNAmGMP"
    "gr0Fiw53aBVqlJUa9TC8egcqMA9krixMxL4ghqyGASghOuqNt1RqQuZbGpjTBV6R5Zp4OV"
    "mu2s0J17II53jbFigXJUdGWiKnpGCJBsbYkIE4lJVOUYh8E6D5apz5Aswp+d0C4YzQ8cC1"
    "XcsrB1hE4Am2TIhIRBrwERzXCWC2SfwsWx1AyxYiaG1/7xcqMe0uPc9BmluxA2cEcyjrWH"
    "IgmCvDDiUJovFEgYP4OdPiCMp4V1YlqaFhUoPt5fX168zRd3l1kwP545vLlxh8gj3uZEeu"
    "tgoX5jiOt+ea41T43eJLZ3VuNwN3aux1ywVU0qGUUYiFjCDoIgqllC0RmCRW5iEMw0KJVS"
    "kbeD+SGTDaFYGPtHk+DrGIAjMUHXhvkYUwjFTbSYIuSMCGZCrwX0ayyE7HN4oBneIj37q3"
    "7nbnfXtYwQAuzhe64xkQibELHRS1wW0gcDQlPWHzQfBQrCSnD5K+qMSx8LqqIRDXkUovHX"
    "If8uomUFK6xpKXMEloC2mx9DaBqZ9olp3yos3Ozdm5OTs3Z+fm7NxslqpHzoBWWyMtMn5U"
    "WXr+LK5exJGWVUeWyKoyOQXV+PgqHlBRfKYs7vs0ja7smdZLz+ZWrH5GavxoykwmTOmYdD"
    "LEe4823mcmtVsHWaFOK6FXso7WMklQIPy9uHh3tXiFHhZjef/xvZG2aWkUpkKDGYRFYBtZ"
    "hJIpgLZuMRbNUY9tF2YYpTAwvKpt4+l0YUp8/P2DntPYcAArR1aNTu7B3qOxMwZTq42jRH"
    "L03UNVVZjdssQS2t+MzbjUmKOOV4lDxNrjEs15vIOyYLe2OS9LhTtN++OORZ+naf9eAzPc"
    "E9ObNq7znNT4mqXCsDI1v2He6wRo1eTGnPFot/N2qw3yfW3darYXBEef6QJiYAtBvALWGM"
    "xrRQcySBKAuVJUhaVzpxbhNlIMVuRNuic/cY3S8rmatHyuWOVgkmGiDYeiOrNhzsPpFb8T"
    "z7h5B/blsoT2jy6c1ZH+26RLA8Y/jghV9KwRqbICHHuWhGL6PGP2kKA8GRlWVkrWYFOJqH"
    "TcLi58J1wv4jILEL5DNh4xe3/FkoAg4E02u1FVMP6n8MgltPqnZNHBL0T0+Vz/YWbTZzZ9"
    "ZtNrhntm05clbPpc/6EvRpYcRi2QjPuPX4uNPtxJ8TBFNxILkg5rBWf8gihKCzrGlZzfwJ"
    "czvBF7KTI5SKwiZmtGTacGBNbxvthmmQ5f67NIZMZfB7QWJ/EmlNKzVDjYREFa7KtUjB/O"
    "pms+WoW7VtFstMz4OKfa6eISP9ji4/vX3TaeAeoVJjQDVbCucexrieyk0N77g1Jepa+KMs"
    "MOBdknOw1EIjmlYchtNMVzgjLkIvUKK1wWCe/iSs+MrqM2SMFa5AJ6bSNBKakjev2Sg72g"
    "EBGnH0OimZNkqik5+k6ZcJzLAU0Q1SOQk1TSFLjcdPyK+IlK3ESXe/HfXr1HDvELVeNMyM"
    "f3+7T2ccJbDgP4cXDOlqBTxdvG0D3B3RIvaVMCN4Xm55zjUiUlb3Ur+VtGcMpFxObez0YU"
    "kSjIQkCcGZEL+D6KlJTFEyydXFUQfTaex5kRCiMCP4EYMXqK8zjmOD0uG8Run8Czl1K6Cd"
    "dOhmzmdAfmdL+jIMpxXNrtY2gOjZ3pN1Ig2SMmob4kq/9A/SVx6k15KjZVWugFV6615Cdk"
    "Dwh+0CwUjKKatJ2STWGk1t2UHNPvMayv7Y0dXIbGPQrKVJ18l1qFB4Zp5UDvlZ52n78wdk"
    "KH8uxoLcH8e/G8zY7WH2q4C47WaFNuS85npcYuFq9KIhMnFEiKTEaW6/SZoUFqXxleWFb2"
    "o/LoSfofTx8vLdYka5DjFdXLj3ylmbpt5Ps3zWsJ9R68+21r41VQuk1d2utKdLNyo1cVVS"
    "wDIJVZi96VCNnItwJW5bCEzDG8pIiCLIsKkyBcvFQH9eXVvwDtzPyeVNGE9145BUfa65VR"
    "ryHvNuufs/4565+z/jnrn993oF93nVMhuUsKJ3OHhvz1n1AJD9sG07j/6FlMNKiHVVweJI"
    "Zmg9xwBfV+W9UHzUr1UJiy0660/IcVugZAvdBD2wls1/8FfvCfy9KB4E0jLsoafU4rsrHa"
    "VhauGYNBaldCrJhtthoeSuQUxib6lm4yJJBKjPUIOXKLTmdQjmcq5MJ4QMUvGf83mvtw48"
    "F/Bw456Xii9JH3Rp58lTOK4vfYQfAH1o0Sv0yCk7cjON+TzxHTISnJEOwvgcj+UnC388L1"
    "XQb1Sk8Gbl/lTZbHWgsv8va8IfGGJYYeffmszt7zScc0cLFJvIWoKxCUwEq50ELIOLu4Wm"
    "TjGATEpmUVJEVYXG+RS3qJrAw7qA5pZ2IUc6DkoxXphLOKCIqRn2a2dmdrd7Z2Z2t3tnY7"
    "DffErN3vKa1tTpCaE6Sa4Dy5nKjW+TcTSrspT7XpAu0g2TIdsswmlFx2Yvlkc87MnDNzYj"
    "kzQzqlqQDVSsbi6fSQPWHRJj+EZghoMiCqkCPKYG/JCoxL9iqjfPXwSwPPeL7VggDt3PNo"
    "yzj/0/fcODsCb0NoUWAaQFyzn8j+mNCT1Zbrib4ePvMaM68x8xozrzHzGj8Ur1FVCjZSwo"
    "cpF9M/G0KSSQiKpYPwdLHqzA3GL/1DDcphH0BTGyCtVgKt5nEOtN0aVXzC72mQU+nx573I"
    "cUKcbxvl4SqGxKZVM1QS9CuJ5+k/LO2ACkkNxqH6K2mFj6TNdTEq0eyxLgb+UcsuKR5WHU"
    "yRSowVS9Fon6fKvWSLipK8c55RF8l+uEiWCscR1gsYMFVTjDZr4dhhMDM5M5Mzp0bO5IsA"
    "nHhFk77ShgetaPLhwQ/Q5gMKgujRirxVpsNZLXVFuq58qu+cZdFgqsz8zMzPzPzMzM8Mys"
    "+09IpOJa+X0s27ZvQO4mj+ojlhCdVSbRclAlMKMYefLQ//p4GH6snTtHLox24xuXNioye9"
    "ZD47oZPdS2LGzV6fSKIvsZJKtNLYeqpWRmMzbVZBZxV0fJ1kVkFnFfRHG+6CCgpbcls3IS"
    "0ztjKacQVOLOHXtY371i5YSmYgHagxtpLEi93x5JvgyVfjyRcDSb/gI6pVaHkqMbo+Kao8"
    "MI8MpE+LMg+cryxMJ4kabTS7VfxzItALsgdYo4wGzLmuN/TRHaGy1Bbj0e6z9rHA2CteFn"
    "lST8o0p7GDbjXfh6jDVmBSMuOvevLNC1lp6kHOsSSc0oQl4ZRqlgSuZTG1/RU2vewvJTO0"
    "1k2fkRvMUV+YqlV++sxH6y2DVJrjGwajHMdPjwHzwy3alTsnn8I6I3o8uCsDmmm8BcTDZz"
    "5NiLyKSrrLJHs5+rSnKIiHlzzocRwczQ9Wjre2S/ioeoMmK9mDQdOnciZDrBtWeeH0k0gw"
    "lkXqgrQ0bU7ElImRqjVdfeT78IX1L2jnl9KPlXRPieTRahCWVnkUoi/p4pMYwpAEsHFkri"
    "Hj23v1emThQbpbBd49cld/Bnab47hUeGw9By8ViJ3jgOIVie0Y8QICQgLB2zg0k66flM8W"
    "jG8h3+7AEI2Lrf0KHb06/hDRMNngOc1xYEs/EJ3n+DavvfVR4akmxbsAAeE8dllNntZxPN"
    "/dHKHr0xwIUK4mzvcIE8Rk9oLSGPFgg4B0oPONOnh7qpoVl+A99apZ8Xvkq2blSoxlS2dR"
    "9bHypbOouMiDSmdFmmit0/QC7WzjblniNt1fOatznGppn9l12uMEHNp1WmmIVOvL1RbIsd"
    "NRmqM4PKUKS6MFiPvupwngILFR+BcDVPa9g9qskVhkUmkjbY+XQSOfRo3Jefw/dKoR9A=="
)
