# Gate交易利润监控工具 - 实现计划

## [x] Task 1: 创建配置文件管理模块
- **Priority**: P0
- **Depends On**: None
- **Description**: 
  - 创建JSON配置文件格式
  - 实现配置文件加载和保存功能
  - 配置包含：API密钥、交易对列表、开仓信息、透明度设置
- **Acceptance Criteria Addressed**: AC-1, AC-4
- **Test Requirements**:
  - `programmatic` TR-1.1: 配置文件能正确加载到内存
  - `programmatic` TR-1.2: 修改配置后能正确保存到文件
- **Notes**: 使用标准json模块，配置文件名为config.json

## [x] Task 2: 实现利润计算逻辑
- **Priority**: P0
- **Depends On**: Task 1
- **Description**: 
  - 根据实时价格和开仓信息计算利润
  - 支持做多和做空两种方向
  - 利润计算公式：做多利润 = (现价 - 开仓价) * 数量；做空利润 = (开仓价 - 现价) * 数量
- **Acceptance Criteria Addressed**: AC-2
- **Test Requirements**:
  - `programmatic` TR-2.1: 做多方向利润计算正确
  - `programmatic` TR-2.2: 做空方向利润计算正确
- **Notes**: 价格数据来自WebSocket实时推送

## [x] Task 3: 创建单行桌面UI界面
- **Priority**: P0
- **Depends On**: Task 2
- **Description**: 
  - 使用tkinter创建单行显示窗口
  - 显示所有交易对的实时价格和利润
  - 利润为正显示绿色，为负显示红色
- **Acceptance Criteria Addressed**: AC-3
- **Test Requirements**:
  - `human-judgment` TR-3.1: 界面为单行显示，不冗余
  - `human-judgment` TR-3.2: 利润颜色区分正确
- **Notes**: 设置窗口置顶，无边框

## [x] Task 4: 实现透明度调节功能
- **Priority**: P1
- **Depends On**: Task 3
- **Description**: 
  - 在配置文件中添加透明度设置（0-100）
  - 启动时应用透明度设置
- **Acceptance Criteria Addressed**: AC-5
- **Test Requirements**:
  - `human-judgment` TR-4.1: 透明度设置生效
  - `programmatic` TR-4.2: 透明度值在配置文件中正确保存
- **Notes**: 使用tkinter的attributes方法设置透明度

## [x] Task 5: 实现老板键功能
- **Priority**: P1
- **Depends On**: Task 3
- **Description**: 
  - 注册Ctrl+G快捷键
  - 实现窗口隐藏/显示切换功能
- **Acceptance Criteria Addressed**: AC-6
- **Test Requirements**:
  - `human-judgment` TR-5.1: 按下Ctrl+G窗口隐藏
  - `human-judgment` TR-5.2: 再次按下Ctrl+G窗口显示
- **Notes**: 使用tkinter的bind方法绑定快捷键

## [x] Task 6: 整合WebSocket和UI更新
- **Priority**: P0
- **Depends On**: Task 2, Task 3
- **Description**: 
  - 修改on_message回调函数
  - 实时更新UI显示的价格和利润
  - 使用线程安全的方式更新UI
- **Acceptance Criteria Addressed**: AC-2, AC-3
- **Test Requirements**:
  - `programmatic` TR-6.1: 收到价格更新时UI能实时刷新
  - `human-judgment` TR-6.2: 界面响应流畅无卡顿
- **Notes**: 使用after方法确保UI更新在主线程执行

## [x] Task 7: 优化界面布局和样式
- **Priority**: P2
- **Depends On**: Task 3
- **Description**: 
  - 优化字体大小和间距
  - 添加适当的padding和边框
  - 确保界面简洁美观
- **Acceptance Criteria Addressed**: AC-3
- **Test Requirements**:
  - `human-judgment` TR-7.1: 界面简洁不冗余
  - `human-judgment` TR-7.2: 信息展示清晰易读
- **Notes**: 采用极简设计风格