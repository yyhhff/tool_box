/**
 * 交付网站配置
 *
 * 三种模式：
 *   mock  - 纯前端模拟，无需任何后端，用于演示/预览完整流程
 *   local - 连接本地或云服务器的 FastAPI 翻译服务（server.py）
 *   cloud - 在 local 基础上，短信验证码走 WorkBuddy 云服务真实 OTP
 *
 * 安全警告：
 *   API_KEY 绝不能出现在面向公网的生产前端！生产环境应把翻译服务放在
 *   自有服务器后，由服务端签发短时令牌，前端只拿令牌不拿长期密钥。
 *   本配置里的 dev key 仅供本地/内网调试。
 */
window.APP_CONFIG = {
  MODE: 'local',                      // 'mock' | 'local' | 'cloud'
  API_BASE: 'http://127.0.0.1:8000', // 翻译服务地址（local/cloud 模式用）
  API_KEY: 'dev-only-key-change-me', // 本地调试密钥；生产环境必须移除！

  // cloud 模式：从 workbuddy_cloud_service 的 publicConfig 填入
  CLOUD: {
    endpoint: '',
    oauthRelayBaseUrl: '',
    publishableKey: '',
  },

  // mock 模式演示用验证码
  MOCK_CODE: '123456',
  // 单订单示例（mock 模式接受任意 6-20 位订单号）
  ORDER_MIN_LEN: 6,
};
