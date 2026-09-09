from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        CREATE TABLE IF NOT EXISTS "proxy" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL /* ID */,
    "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 创建时间 */,
    "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 更新时间 */,
    "name" VARCHAR(50) NOT NULL /* 名称 */,
    "slug" VARCHAR(64) NOT NULL /* 调用标识（请求体 model 参数取值，用户内唯一） */,
    "provider" VARCHAR(32) NOT NULL /* 模型提供商 key */,
    "base_url" VARCHAR(500) NOT NULL /* 上游 Base URL */,
    "upstream_api_key" VARCHAR(500) NOT NULL /* 上游 API Key（不回显） */,
    "upstream_model" VARCHAR(100) NOT NULL /* 上游模型标识（转发时替换 model 参数） */,
    "enabled" INT NOT NULL DEFAULT 1 /* 启停状态 */,
    "user_id" INT NOT NULL REFERENCES "user" ("id") ON DELETE CASCADE /* 所属用户 */,
    CONSTRAINT "uid_proxy_user_id_5539dc" UNIQUE ("user_id", "slug")
) /* 模型代理配置：调用方经代理端点以 slug 定位该配置转发上游。 */;
CREATE INDEX IF NOT EXISTS "idx_proxy_slug_c7ca2f" ON "proxy" ("slug");
        CREATE TABLE IF NOT EXISTS "proxy_rule" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL /* ID */,
    "proxy_id" INT NOT NULL REFERENCES "proxy" ("id") ON DELETE CASCADE /* 代理 */,
    "rule_id" INT NOT NULL REFERENCES "safety_rule" ("id") ON DELETE CASCADE /* 规则 */,
    CONSTRAINT "uid_proxy_rule_proxy_i_d27214" UNIQUE ("proxy_id", "rule_id")
) /* 代理-规则多对多绑定（显式中间表，便于替换\/级联清理\/计数）。 */;
        CREATE TABLE IF NOT EXISTS "api_key" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL /* ID */,
    "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 创建时间 */,
    "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 更新时间 */,
    "name" VARCHAR(50) NOT NULL /* 名称 */,
    "key" VARCHAR(64) NOT NULL UNIQUE /* 密钥明文（仅保存与鉴权使用，接口不回显） */,
    "masked_key" VARCHAR(20) NOT NULL /* 掩码展示 */,
    "user_id" INT NOT NULL REFERENCES "user" ("id") ON DELETE CASCADE /* 所属用户 */
) /* 代理层调用密钥：唯一确定用户身份；明文仅创建时展示一次。 */;
        CREATE TABLE IF NOT EXISTS "safety_rule" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL /* ID */,
    "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 创建时间 */,
    "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 更新时间 */,
    "name" VARCHAR(50) NOT NULL /* 规则名称（用户内唯一） */,
    "rule_type" VARCHAR(9) NOT NULL /* 规则类型 */,
    "target" VARCHAR(6) NOT NULL /* 判定对象（输入\/输出） */,
    "enabled" INT NOT NULL DEFAULT 1 /* 启停状态 */,
    "config" JSON NOT NULL /* 规则参数配置（按 rule_type 判别校验） */,
    "user_id" INT NOT NULL REFERENCES "user" ("id") ON DELETE CASCADE /* 所属用户 */,
    CONSTRAINT "uid_safety_rule_user_id_353011" UNIQUE ("user_id", "name")
) /* 安全规则：基础规则（word_list\/pattern\/length\/json）与 AI 规则（ai）。 */;
CREATE INDEX IF NOT EXISTS "idx_safety_rule_rule_ty_e4ef5c" ON "safety_rule" ("rule_type");
        CREATE TABLE IF NOT EXISTS "safety_model" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL /* ID */,
    "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 创建时间 */,
    "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP /* 更新时间 */,
    "name" VARCHAR(50) NOT NULL /* 名称 */,
    "provider" VARCHAR(32) NOT NULL /* 模型提供商 key */,
    "base_url" VARCHAR(500) NOT NULL /* Base URL */,
    "model" VARCHAR(100) NOT NULL /* 模型标识 */,
    "api_key" VARCHAR(500) NOT NULL /* API Key（不回显） */,
    "user_id" INT NOT NULL REFERENCES "user" ("id") ON DELETE CASCADE /* 所属用户 */
) /* 安全模型：AI 规则专用的 OpenAI 兼容审核模型配置。 */;
"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        DROP TABLE IF EXISTS "proxy";
        DROP TABLE IF EXISTS "proxy_rule";
        DROP TABLE IF EXISTS "api_key";
        DROP TABLE IF EXISTS "safety_rule";
        DROP TABLE IF EXISTS "safety_model";
"""
MODELS_STATE = (
    "eJztXemPm0gW/1csf8pIPRPMTbRaqTvHTm+Ojjqd3dUkkcVRuJm2wWMgSWvU//vWKwwUUN"
    "CAweCELzmq3jPFr6538/d841lo7f92vnXmz2Z/z119g/A/6Oaz2VzfbtNGaAh0Y03o9D2B"
    "4Qc73Qxwk62vfYSbLOSbO2cbOJ6LW91wvYZGz8SEjrtKm0LX+StEy8BboeAW7XDHpy+42X"
    "Et9B358X+3d0vbQWsrM0jHgmeT9mVwvyVtl27wihDC04yl6a3DjZsSb++DW89NqB03gNYV"
    "ctFODxD8fLALYfgwuv1Lxm8UjTQliYZI8VjI1sN1QL1uBoP55Ys5GwPTcwE/PBqfvOAKnv"
    "IrvxAVURVkUcUkZCRJi/IQvV767hEjecq7m/kD6dcDPaIgMKa4mTsEL7vUgyJ+L3BP4GwQ"
    "G8QsZw5Ma8/6W/yPPLQxkFXYxg0puOmCqkb3cyjxCwP/iek+h7Jky59DTbLFmpjjN7Ou3P"
    "X9fjorAL65fPvyw8352/fwyxvf/2tNgDu/eQk9PGm9z7U+kX+Bdg9vkmjjJD8y++/lze8z"
    "+O/sj6t3Lwmunh+sduSJKd3NH3MYkx4G3tL1vi11i1p5cWsMF6ZMpzvcWi2nO8s5tumWZV"
    "uEiTa4n3i694NPZ3urB7fFeX5+q+/YcxzT52YXg9XNfNY8G8/fX34OVUyFN7Ct1p3Fjf59"
    "uUbuCr/Cs9mC4yqm8T/n189/P79+gqlyc/Nu38VHfQ8ZODf4VvIY9wwA+tINNwTUSzwq3T"
    "VRAdyUe2B4MbaGreB9Yoo82TMa/NuS2uAs10A5v/5TjOU8wn642ei7+yZrlmIZFa6KoeKz"
    "SESm0QZXqdb6lSrWr1Rcv4G+8ptAG9OP4TiQVU4BUBU06HEA8qd9R0lS0GDo5t03fWctCz"
    "0e75XRFrs2/Cbforv6ikAFLwlvkMrir9H9nC2lQ89jgvrybk/0mLA+hzWMBAy9yOFbVSJr"
    "WzU5aJF4FbcYJty2oi59Dm17gcUtSeJt4OLw+ldUGQGNpsf0Mi/giVSRbgCNbREuA25wDs"
    "FppCpk10gsEU4yJdyuaIIe/75s8IvPocBxfH5ZnNTAJ8VnUnwmxWdSfCbFp9V0FxQf8ncD"
    "SSem70vSabB9Rc6Cm8Lm2omNtaTGCqExLzPu5YS6QO7Ju8Gx7RWTvdvp+9m2OTW+pUXbso"
    "BSIi1Ao/EK7CVFFKBXseObH3OZuF2AX5MEkCkwPfDKFvyyLCBCo7VSoMQ6GpRYrkKJBS1V"
    "9+/wcdVw4rJcw+8DjLYGUhi3oKWnNgjzdfYEX74n+MKeCH20WzaSuyiOx4Wv3qHlRY6Aim"
    "jR9nhSWUGHyiJbhPWVt0POysV6TcHCkkNzrwR93P/MqaD6EK+XuDU963b6t0Top5cRfmn8"
    "qiiItvX5h+fnL17OHwbSRkPLCd54qzlLH437zio1UqBarvdkfTqQPuXEd4CUDBnT5fvwQM"
    "M1swcvwCD0WT3eFlacE69JBgV+S3w4fUXr+ZdJqWtxfJxNSt3PKeVPSt1PNd0FpW6UYldt"
    "lSSVCY57WGbxa6oY0zxHcwPM59UAHqol96BzRZJCA2BTjoFhlXgNK7oqBwZtWQejtKRIdb"
    "WBnmE9EXcgG9iMk1UwAWS73Xpd8God7xWvlnuvoK++M7tkyR7fgV0D2YPc14t6bsEKr2Ae"
    "1tGHXDwO6WGRF7wk1bG3SFK5wQX6cgdBpG/Vv/lThqNd/L8umLcWb2DxTebAjgXWrGGufi"
    "yDbfETsGbssO7/UhgLfEdDk2PeVaIJZlekibRc/ASsshKx6IrWxv9lKIjxu/nBUt+xgiz+"
    "/eHqXRnEWb4cwh9d/PafLMcMzmZrxw++1MB7D2Ynqgh9MEiCSU5cpeYtVoEf4JHROuLt/+"
    "Tt+f/yJ8PzN1cXeXUCfuCibJUbnsUQGqrmIMc4tkmwLTFxN2D4QaCQawbCHHsSnC1odJig"
    "UahRlmvQy/DyPYjAAhhzFXEk+gVRZHUMAMPQUa28pVwjUt/SwJw28EoLvo6Xc8GXuzmhL4"
    "twzm7bAOUi58BIy+SWFG3JxBibChgOFbVVFKJQB2ihHGehAHNq/G6AcIbpeOA6ru2xAZYQ"
    "eIJtCyISkQ72CJ5vBfCiTvzsojyAdlGIoHX8vV+IodpdeN4a6W7JCZxhzKFsYM6eYC4NO5"
    "RliMaTRB7i5yybJyjjU1mT5ZqKSQW2F1dXbzJX38XlTQ7kj28vXmLwCfaYyIlcbSUuzGEc"
    "b+933ndmFGjUcVblctsmJDVCQGPDkGpkoyq1hQh2OFtGcQwlHWEZ6eYKMu0sl6KDgqlw0I"
    "vbpZm/DlezONoSpHiQO2GP0b+v2rIJMqi1IPEX4AlBgloa/HkKQ2a4Kz8lPnB4QuQinMJA"
    "J4/h5DGcPIYV0z15DOcMj+EUBtpVGCi5jBogGdMPn5JFX+4kh0glsaFRJCht3cIKkzAjgt"
    "KMNnWR+xtEUE4w41DQjCtyoUrZ1JHxhIJiGe+rY7FC6iocEhTP8PuAluJkwYKMOluDi00S"
    "5dk+WHV4rdbQfbQMd42UWppneJxT6XR2gQc2+3j9pt3B00PaYrjFD0T6ZknlrdU2gTF4R4"
    "X2+fvL2Wt0n4amdxVY3u9UkHOy1UQknGOahtxBU7wnKEUuEq+wwGUTMzzPvDPazloveevI"
    "BfSaGoQort6sQcW5Si72gkBErEEcMWomPtWh7UCjD0+bsgKeTVkB5cZJyncartHSwK+IR8"
    "Tw3F3s2V+9vkZr4u0ox5kYH6/30W3HPc+buZXKAH7o3WZL0Cmz28bQPWK7Xe5iukY5/L/i"
    "20wzRWIh0vCfGsl8N+zk3wqCWy4ybEa3XySISDZHVBzeiowL+HdUOcmOE22D9KqIvhufxg"
    "4SlZPAPoE4KRrFU7hf9QV9XdZI4z+BsTNNuomtnUzZZNPt2aYbbY9G6NEsw9/Fjf3jXccy"
    "wWXQCD+KY3j40jNiFOJLsvsPlF8Sp96Yl2JdoYXecGypJb8gO0Dwg26jYBDRpOmSrAsjte"
    "/GlBF6jWF942yc4CI071DAEnXyJJUCD0zTcg3USyMlnwqNntClPDlaGZj/KJ63ydH6U013"
    "wdEaHcpNjfNZrqFrxmiyBHNqiaDZqQqZWb5VtcFeUmBML2RF/5ZePQn98eRxZs6GomtKXD"
    "Yn8pVm0rdIGbz6KQVdazro+9bBu4B5TF04q1J0s3yDJxertgmQKgubPpWIsVFoBKzGYw6F"
    "5wRZlURFkVQuQbjYVQX1xeW/AO3M+h5V7OS1xzbBkfZqYdSraXeb5M9J/pzkz0n+nOTPHz"
    "vQr73MqWoWJFzzCn9oyF/3Ve5gsE0wjelbYdpptiQF6mGFF3qJodkgN1xC2n+jNOEsVwf5"
    "qa1Opfk/7NA1AeqZETrrwHH93+CB/5wzJ0KwzDg3O6qqGelYTQsMHDuFFWLFHKvR9FAspz"
    "A3UUn9ZEouXxA5QoncouOZlOOpCrkwHhDxGfP/Vnfvbzz4s+eQk5Y3SrnCUd+9QEa+zClF"
    "8XvsIPgDy0aJXybBydsRnO/IVwnokJRkCvZdwLLvCm53Xri6zaBe6snA7cu8yvJQqeFF3p"
    "63JN6QoejR3WdV+p5PCNPAxTrxFpKhQlDCQs6FFkLG2fnlLBvHIKJFEqOuyKo4u9oil1BJ"
    "CwVOUAPSzqQo5kDNRyvSCWclERQDj2bSdidtd9J2J2130nZbTffItN0fKa1tSpCaEqTq4D"
    "y6nKjG+TcjSrthp9q0gbaXbJkWWWYjSi47sXyyKWdmypk5sZyZPp3SVIBqqcXi8fSQvcGi"
    "SX4IbSGgjQH7DyMqoG8pKsxLtpdTv3n4pcHO+HSrBwHauU+jI+Ppn77nxtkR8H2lWcHSAO"
    "y680j2x4hGVlmuJ/qIyGTXmOwak11jsmtMdo2fyq6RyUpMbByxEN5PuZjurSEkmYSgyJyE"
    "xz9xn/mB4Uv/UJNyWB1UrQbSWinQWvE77LsVKqnk+zjIKffw617ieTHOt43ycFVTXqRVMz"
    "QS9CtLT9P/2PoBFZJqzEN5sdRCrdSpLkYpmh3WxcAPtR1G8bDyYIqUY6hYilrnPFXuJVtU"
    "lOSdC5w2S87DWbJVeJ5YvcACpumq2WQvHDsMZjLOTMaZUzPO5IsAnHhFk67ShnutaPLh3g"
    "/Q5gMKgmhoRbtVhuCs0nRFSJc+RTtlWdRYKpN9ZrLPTPaZyT7Tq32moVd0LHm9lGzeNqO3"
    "F0fzV30dMkwt5XpRwjCmEHN4LDv8nwYeqiePU8uhh91gcefYBk96yXx2wiCnl8wNm70+kk"
    "RfoiUxpNJYeyoXRmM1bRJBJxF0eJlkEkEnEfRnm+6CCDqOb9i3F0a7+4h99wm/rmPeNXbB"
    "Ujw9yUC1sZVlQWqPp1AHT6EcT6EYSPoVX1GNQstTjsHlSUkTwPLIQfr0YV9D7SVwFG10p1"
    "H8c8LQCbIHaKOcDpZzw6j7JfD+K0ttMR6NNn3CMPSOVySB1JOyrHGcoFvd9yHqsBGYFM/w"
    "u55886LBd+qzVhJerWMl4dVyKwn0FT5oilUv5ytjhT72PdOU73ifMy3z09NfM5Vtk1SaE2"
    "oGoxzHT48B88Mt2rGdk49hnWEd2ddjRSTAZz4tiLyKSrorJHs5+rSnJEqHlzzocB7Wuh8s"
    "197KYdijqhWaLGcHCk2XwpkCsW5Y5IXbTybBWDapC9JQtTkRVSZGqlJ19ZHvw3fDv6Kdzz"
    "Q/lpp7GJxHq0HIrPIoRl/SxTcxhCGJoOMofE2Lb+fV65GNJ+l2GXh3yF3+GThNrmMm89By"
    "Dt4qEDvHg4lXIrpjZBcQERIJ3uahmXTdpHw2sPgW8u0ODNE43zqv0dGr4/cRDZNPUP7usE"
    "rRNA5f+eGgocuyHAhQrhTMjwgThCJ2gtIQYVC9gNRZxaiuikXFlWdPvVhU/B75YlG5ylrZ"
    "ilFUWah8xSgqHPCgilGRAFbpKzxHO8e8nTO8hfuesyp/oZ7STB7DDhdg3x7DUvm7XEwsF7"
    "yPnYVRH8X+LYmwNRqAuCc/TQB7CQnCTwwQq8x/ZbJEzDKqbImm10uvAT+DhqI8/B+0MB52"
)
