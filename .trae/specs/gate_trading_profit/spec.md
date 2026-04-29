# Gate交易利润监控工具 - 产品需求文档

## Overview
- **Summary**: 基于Gate.io期货WebSocket API的实时交易利润监控工具，在Windows 11桌面以极简单行界面显示所有配置交易对的实时利润。
- **Purpose**: 为用户提供一个轻量、高效的交易利润监控工具，在不占用过多屏幕空间的情况下实时显示交易盈亏状态。
- **Target Users**: 加密货币期货交易者，需要实时监控持仓利润的用户。

## Goals
- 实时获取Gate.io期货交易对价格数据
- 支持手工配置开仓价格、数量、做多/做空方向
- 自动计算并显示实时利润
- Windows 11桌面单行极简界面显示
- 配置文件保存功能
- 透明度可调
- 老板键(ctrl+g)隐藏/显示功能

## Non-Goals (Out of Scope)
- 不支持下单交易功能
- 不支持复杂的图表分析
- 不支持多个账户管理
- 不支持移动端

## Background & Context
现有代码已实现Gate.io WebSocket连接和实时价格订阅功能。在此基础上需要增加：
- 持仓配置管理
- 利润计算逻辑
- 桌面UI显示
- 配置持久化
- 透明度和老板键功能

## Functional Requirements
- **FR-1**: 支持配置多个交易对的开仓信息（合约名称、开仓价格、数量、方向）
- **FR-2**: 根据实时价格自动计算每个交易对的利润
- **FR-3**: 在Windows桌面以单行极简界面显示所有交易对利润
- **FR-4**: 支持配置文件的保存和加载
- **FR-5**: 支持调节界面透明度
- **FR-6**: 支持老板键(ctrl+g)快速隐藏/显示界面

## Non-Functional Requirements
- **NFR-1**: 界面响应延迟<500ms
- **NFR-2**: 内存占用<50MB
- **NFR-3**: 支持Windows 11系统
- **NFR-4**: 界面简洁不冗余

## Constraints
- **Technical**: Python 3.8+, Windows 11, 需要GUI库（如tkinter或PyQt）
- **Business**: 仅监控功能，不涉及交易操作
- **Dependencies**: websocket-client库

## Assumptions
- 用户已拥有Gate.io API Key和Secret
- 用户使用Windows 11操作系统
- 用户了解期货交易的做多/做空概念

## Acceptance Criteria

### AC-1: 配置开仓信息
- **Given**: 用户在配置文件中定义了交易对信息
- **When**: 程序启动时
- **Then**: 程序应加载配置并显示在界面上
- **Verification**: `human-judgment`

### AC-2: 实时利润计算
- **Given**: WebSocket连接正常，有实时价格数据
- **When**: 收到新价格时
- **Then**: 应自动计算并更新显示利润
- **Verification**: `programmatic`

### AC-3: 单行界面显示
- **Given**: 程序运行中
- **When**: 用户查看桌面
- **Then**: 界面应为单行显示，包含所有交易对利润
- **Verification**: `human-judgment`

### AC-4: 配置文件保存
- **Given**: 用户修改了配置
- **When**: 程序退出时
- **Then**: 配置应保存到配置文件
- **Verification**: `programmatic`

### AC-5: 透明度调节
- **Given**: 程序运行中
- **When**: 用户调节透明度
- **Then**: 界面透明度应相应变化
- **Verification**: `human-judgment`

### AC-6: 老板键功能
- **Given**: 程序运行中
- **When**: 用户按下ctrl+g
- **Then**: 界面应隐藏/显示切换
- **Verification**: `human-judgment`

## Open Questions
- [ ] GUI库选择：tkinter（内置）还是PyQt（更强大但需要额外安装）
- [ ] 配置文件格式：JSON还是INI