"""
AI API Key Validator - Graphical User Interface
现代化的 API Key 验证工具界面
"""

import customtkinter as ctk
import threading
import asyncio
from datetime import datetime
from typing import Dict, List
from api_validator import (
    get_validator, get_supported_providers, ValidationResult,
    VALIDATORS, detect_provider, auto_validate
)
import json
import os
from tkinter import messagebox, filedialog


class ApiKeyValidatorApp:
    """API Key 验证器应用主类"""

    def __init__(self):
        # 设置主题
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # 创建主窗口
        self.root = ctk.CTk()
        self.root.title("AI API Key Validator")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)

        # 存储验证结果
        self.results: List[ValidationResult] = []

        # 创建界面
        self.create_widgets()

    def create_widgets(self):
        """创建界面组件"""

        # 配置网格权重
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # ==================== 左侧控制面板（滚动框架）====================
        self.left_panel = ctk.CTkScrollableFrame(self.root, width=360)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # 标题
        self.title_label = ctk.CTkLabel(
            self.left_panel,
            text="AI API Key Validator",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.title_label.pack(pady=(10, 15))

        # 提供商选择
        self.provider_label = ctk.CTkLabel(
            self.left_panel,
            text="选择提供商:",
            font=ctk.CTkFont(size=13)
        )
        self.provider_label.pack(pady=(5, 3))

        self.provider_var = ctk.StringVar(value="OpenAI")
        self.provider_menu = ctk.CTkOptionMenu(
            self.left_panel,
            values=get_supported_providers(),
            variable=self.provider_var,
            command=self.on_provider_change,
            font=ctk.CTkFont(size=12),
            width=320
        )
        self.provider_menu.pack(pady=(0, 10))

        # API Key 输入框（多行）
        self.api_key_label = ctk.CTkLabel(
            self.left_panel,
            text="API Key (每行一个):",
            font=ctk.CTkFont(size=13)
        )
        self.api_key_label.pack(pady=(5, 3))

        self.api_key_entry = ctk.CTkTextbox(
            self.left_panel,
            width=320,
            height=100,
            font=ctk.CTkFont(size=12)
        )
        self.api_key_entry.pack(pady=(0, 3))
        
        # 输入框操作按钮区域
        self.input_btn_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.input_btn_frame.pack(pady=(0, 8))
        
        # 清空输入框按钮
        self.clear_input_btn = ctk.CTkButton(
            self.input_btn_frame,
            text="清空",
            command=self.clear_input,
            height=28,
            width=157,
            font=ctk.CTkFont(size=11),
            fg_color="#555555",
            hover_color="#333333"
        )
        self.clear_input_btn.pack(side="left", padx=(0, 6))
        
        # 从文件导入按钮
        self.import_file_btn = ctk.CTkButton(
            self.input_btn_frame,
            text="从文件导入",
            command=self.import_from_file,
            height=28,
            width=157,
            font=ctk.CTkFont(size=11),
            fg_color="#3498db",
            hover_color="#2980b9"
        )
        self.import_file_btn.pack(side="left")

        # 额外参数框（用于某些需要额外参数的提供商）
        self.extra_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.extra_frame.pack(fill="x", pady=5)

        # 验证按钮
        self.validate_btn = ctk.CTkButton(
            self.left_panel,
            text="验证 API Key",
            command=self.validate_single,
            height=38,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1f6aa5",
            hover_color="#144870"
        )
        self.validate_btn.pack(pady=(10, 3), fill="x", padx=5)

        # 自动识别验证按钮
        self.auto_validate_btn = ctk.CTkButton(
            self.left_panel,
            text="自动识别并验证",
            command=self.auto_detect_and_validate,
            height=35,
            font=ctk.CTkFont(size=12),
            fg_color="#9b59b6",
            hover_color="#7d3c98"
        )
        self.auto_validate_btn.pack(pady=(3, 3), fill="x", padx=5)

        # 检测结果标签
        self.detect_result_label = ctk.CTkLabel(
            self.left_panel,
            text="",
            font=ctk.CTkFont(size=10),
            text_color="#a8dadc",
            wraplength=300
        )
        self.detect_result_label.pack(pady=(0, 5))

        # 状态标签
        self.status_label = ctk.CTkLabel(
            self.left_panel,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.status_label.pack(pady=10)

        # ==================== 右侧结果面板 ====================
        self.right_panel = ctk.CTkFrame(self.root)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.right_panel.grid_columnconfigure(0, weight=1)
        self.right_panel.grid_rowconfigure(1, weight=1)

        # 结果标题
        self.result_title = ctk.CTkLabel(
            self.right_panel,
            text="验证结果",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.result_title.grid(row=0, column=0, pady=(15, 10))

        # 结果显示区域（使用滚动框架）
        self.result_frame = ctk.CTkScrollableFrame(
            self.right_panel,
            label_text="",
            label_fg_color="transparent"
        )
        self.result_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        # 导出按钮
        self.export_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.export_frame.grid(row=2, column=0, pady=10)

        self.export_json_btn = ctk.CTkButton(
            self.export_frame,
            text="导出为 JSON",
            command=self.export_json,
            width=120,
            font=ctk.CTkFont(size=12)
        )
        self.export_json_btn.pack(side="left", padx=5)

        self.export_csv_btn = ctk.CTkButton(
            self.export_frame,
            text="导出为 CSV",
            command=self.export_csv,
            width=120,
            font=ctk.CTkFont(size=12)
        )
        self.export_csv_btn.pack(side="left", padx=5)

        self.clear_btn = ctk.CTkButton(
            self.export_frame,
            text="清空结果",
            command=self.clear_results,
            width=120,
            font=ctk.CTkFont(size=12),
            fg_color="#d62828",
            hover_color="#9b1b1b"
        )
        self.clear_btn.pack(side="left", padx=5)

        # 初始化额外参数框
        self.update_extra_fields()

    def on_provider_change(self, choice):
        """提供商改变时更新界面"""
        self.api_key_entry.delete("1.0", "end")
        self.update_extra_fields()

    def get_api_keys(self) -> List[str]:
        """获取所有输入的 API Key（支持多行）"""
        text = self.api_key_entry.get("1.0", "end-1c")
        keys = [line.strip() for line in text.split('\n') if line.strip()]
        return keys
    
    def clear_input(self):
        """清空输入框"""
        self.api_key_entry.delete("1.0", "end")
        self.status_label.configure(text="输入框已清空", text_color="gray")
    
    def import_from_file(self):
        """从文件导入 API Key"""
        file_path = filedialog.askopenfilename(
            title="选择 API Key 文件",
            filetypes=[
                ("文本文件", "*.txt"),
                ("JSON 文件", "*.json"),
                ("CSV 文件", "*.csv"),
                ("所有文件", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            imported_keys = []
            
            # 根据文件类型解析
            if file_path.endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # 支持多种 JSON 格式
                    if isinstance(data, list):
                        # 数组格式: ["key1", "key2"] 或 [{"api_key": "xxx"}, ...]
                        for item in data:
                            if isinstance(item, str):
                                imported_keys.append(item.strip())
                            elif isinstance(item, dict):
                                # 尝试多个可能的字段名
                                for key_field in ['api_key', 'key', 'apiKey', 'api_key_value']:
                                    if key_field in item and item[key_field]:
                                        imported_keys.append(item[key_field].strip())
                                        break
                    elif isinstance(data, dict):
                        # 对象格式: {"keys": ["key1", "key2"]} 或 {"api_key": "xxx"}
                        for key_field in ['api_keys', 'keys', 'api_key', 'key']:
                            if key_field in data:
                                value = data[key_field]
                                if isinstance(value, list):
                                    imported_keys.extend([k.strip() if isinstance(k, str) else k.get('api_key', '').strip() for k in value if k])
                                elif isinstance(value, str):
                                    imported_keys.append(value.strip())
            
            elif file_path.endswith('.csv'):
                with open(file_path, 'r', encoding='utf-8-sig') as f:
                    lines = f.readlines()
                    
                    # 尝试解析 CSV，查找包含 api_key 的列
                    if lines:
                        header = lines[0].strip().split(',')
                        header = [h.strip().strip('"').strip("'") for h in header]
                        
                        # 查找 API Key 列
                        key_col_index = -1
                        for i, col in enumerate(header):
                            col_lower = col.lower()
                            if 'api_key' in col_lower or 'key' in col_lower or 'apikey' in col_lower:
                                key_col_index = i
                                break
                        
                        # 如果找到列或只有一列
                        for line in lines[1:]:
                            cols = line.strip().split(',')
                            cols = [c.strip().strip('"').strip("'") for c in cols]
                            
                            if key_col_index >= 0 and key_col_index < len(cols):
                                key = cols[key_col_index]
                            elif len(cols) == 1:
                                key = cols[0]
                            else:
                                continue
                            
                            if key:
                                imported_keys.append(key)
            
            else:
                # 默认按文本文件处理，每行一个
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        # 跳过空行和注释
                        if line and not line.startswith('#') and not line.startswith('//'):
                            imported_keys.append(line)
            
            # 过滤空值
            imported_keys = [k for k in imported_keys if k]
            
            if not imported_keys:
                messagebox.showwarning("导入失败", "未从文件中找到有效的 API Key")
                return
            
            # 询问是否追加或覆盖
            current_keys = self.get_api_keys()
            if current_keys:
                action = messagebox.askyesnocancel(
                    "导入选项",
                    f"当前输入框已有 {len(current_keys)} 个 Key\n\n"
                    f"从文件导入 {len(imported_keys)} 个 Key\n\n"
                    f"选择「是」: 追加到现有内容\n"
                    f"选择「否」: 覆盖现有内容"
                )
                
                if action is None:
                    return
                elif action is False:
                    # 覆盖
                    self.api_key_entry.delete("1.0", "end")
            
            # 填入导入的 Key
            for key in imported_keys:
                self.api_key_entry.insert("end", key + "\n")
            
            total_keys = len(self.get_api_keys())
            self.status_label.configure(
                text=f"已导入 {len(imported_keys)} 个 Key，共 {total_keys} 个",
                text_color="#2a9d8f"
            )
            
            # 成功弹窗
            msg = f"✅ 导入成功\n\n"
            msg += f"文件: {os.path.basename(file_path)}\n"
            msg += f"导入数量: {len(imported_keys)} 个\n"
            msg += f"当前总数: {total_keys} 个"
            messagebox.showinfo("导入成功", msg)
            
        except Exception as e:
            messagebox.showerror("导入失败", f"读取文件失败:\n{str(e)}")

    def update_extra_fields(self):
        """更新额外参数输入框"""
        # 清除旧的控件
        for widget in self.extra_frame.winfo_children():
            widget.destroy()

        provider = self.provider_var.get()

        # Azure OpenAI 需要 endpoint
        if provider == "Azure OpenAI":
            self.endpoint_label = ctk.CTkLabel(
                self.extra_frame,
                text="Endpoint:",
                font=ctk.CTkFont(size=11)
            )
            self.endpoint_label.pack(pady=(3, 2))

            self.endpoint_entry = ctk.CTkEntry(
                self.extra_frame,
                placeholder_text="https://your-resource.openai.azure.com/",
                width=320,
                height=30
            )
            self.endpoint_entry.pack(pady=(0, 5))

        # 文心一言需要 Secret Key
        elif provider == "文心一言":
            self.secret_label = ctk.CTkLabel(
                self.extra_frame,
                text="Secret Key:",
                font=ctk.CTkFont(size=11)
            )
            self.secret_label.pack(pady=(3, 2))

            self.secret_entry = ctk.CTkEntry(
                self.extra_frame,
                placeholder_text="请输入 Secret Key",
                show="*",
                width=320,
                height=30
            )
            self.secret_entry.pack(pady=(0, 5))

        # 讯飞星火需要多个参数
        elif provider == "讯飞星火":
            self.secret_label = ctk.CTkLabel(
                self.extra_frame,
                text="API Secret:",
                font=ctk.CTkFont(size=11)
            )
            self.secret_label.pack(pady=(3, 2))

            self.secret_entry = ctk.CTkEntry(
                self.extra_frame,
                placeholder_text="请输入 API Secret",
                show="*",
                width=320,
                height=30
            )
            self.secret_entry.pack(pady=(0, 5))

            self.appid_label = ctk.CTkLabel(
                self.extra_frame,
                text="App ID:",
                font=ctk.CTkFont(size=11)
            )
            self.appid_label.pack(pady=(3, 2))

            self.appid_entry = ctk.CTkEntry(
                self.extra_frame,
                placeholder_text="请输入 App ID",
                width=320,
                height=30
            )
            self.appid_entry.pack(pady=(0, 5))

    async def _validate_with_cleanup(self, validator):
        """执行验证并清理资源"""
        try:
            result = await validator.validate()
            return result
        finally:
            await validator.close_session()

    def run_async_validation(self, validator):
        """异步运行验证"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(self._validate_with_cleanup(validator))
            return result
        finally:
            loop.close()

    def validate_single(self):
        """验证 API Key（支持多行批量验证）"""
        api_keys = self.get_api_keys()

        if not api_keys:
            self.status_label.configure(text="请输入 API Key", text_color="#e63946")
            messagebox.showwarning("输入提示", "请输入 API Key 后再进行验证\n\n支持每行输入一个 Key，批量验证")
            return

        provider = self.provider_var.get()
        
        # 如果有多个 Key，提示用户确认
        if len(api_keys) > 1:
            confirm = messagebox.askyesno(
                "批量验证确认",
                f"检测到 {len(api_keys)} 个 API Key\n\n"
                f"提供商: {provider}\n"
                f"是否开始批量验证？"
            )
            if not confirm:
                return

        # 禁用按钮
        self.validate_btn.configure(state="disabled", text="验证中...")
        self.status_label.configure(text=f"正在验证 {len(api_keys)} 个 Key...", text_color="#f4a261")

        # 统计结果
        self.single_validate_stats = {"total": len(api_keys), "success": 0, "failed": 0, "results": []}

        # 在线程中运行验证
        def validate_thread():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                # 获取额外参数
                kwargs = {}
                if provider == "Azure OpenAI":
                    if hasattr(self, 'endpoint_entry'):
                        kwargs['endpoint'] = self.endpoint_entry.get().strip()
                elif provider == "文心一言":
                    if hasattr(self, 'secret_entry'):
                        kwargs['secret_key'] = self.secret_entry.get().strip()
                elif provider == "讯飞星火":
                    if hasattr(self, 'secret_entry'):
                        kwargs['api_secret'] = self.secret_entry.get().strip()
                    if hasattr(self, 'appid_entry'):
                        kwargs['app_id'] = self.appid_entry.get().strip()

                for api_key in api_keys:
                    try:
                        validator = get_validator(provider, api_key, **kwargs)
                        result = loop.run_until_complete(self._validate_with_cleanup(validator))
                        
                        # 添加到结果列表
                        self.results.append(result)
                        self.single_validate_stats["results"].append(result)
                        
                        if result.is_valid:
                            self.single_validate_stats["success"] += 1
                        else:
                            self.single_validate_stats["failed"] += 1

                        # 更新界面
                        self.root.after(0, lambda r=result: self.display_result(r))
                        
                    except Exception as e:
                        # 创建失败结果
                        error_result = ValidationResult(
                            provider=provider,
                            model="",
                            is_valid=False,
                            message=f"验证出错: {str(e)}",
                            response_time=0,
                            timestamp=datetime.now().isoformat()
                        )
                        self.results.append(error_result)
                        self.single_validate_stats["results"].append(error_result)
                        self.single_validate_stats["failed"] += 1
                        self.root.after(0, lambda r=error_result: self.display_result(r))

                # 更新最终状态
                self.root.after(0, lambda: self.validate_btn.configure(state="normal", text="验证 API Key"))
                self.root.after(0, lambda: self.status_label.configure(
                    text=f"验证完成: {self.single_validate_stats['success']}/{self.single_validate_stats['total']} 成功",
                    text_color="#2a9d8f" if self.single_validate_stats['success'] > 0 else "#e63946"
                ))
                
                # 弹窗回显
                def show_result():
                    stats = self.single_validate_stats
                    if stats['total'] == 1:
                        result = stats['results'][0]
                        if result.is_valid:
                            msg = f"✅ 验证成功\n\n"
                            msg += f"提供商: {result.provider}\n"
                            msg += f"状态: API Key 有效\n"
                            msg += f"响应时间: {result.response_time:.2f}s\n"
                            if result.details:
                                if "available_models" in result.details:
                                    models = result.details["available_models"]
                                    msg += f"可用模型: {len(models)} 个\n"
                                elif "models" in result.details:
                                    models = result.details["models"]
                                    msg += f"可访问模型: {len(models)} 个\n"
                            messagebox.showinfo("验证结果", msg)
                        else:
                            msg = f"❌ 验证失败\n\n"
                            msg += f"提供商: {result.provider}\n"
                            msg += f"错误信息: {result.message}\n"
                            msg += f"响应时间: {result.response_time:.2f}s"
                            messagebox.showerror("验证结果", msg)
                    else:
                        msg = f"📊 批量验证完成\n\n"
                        msg += f"总计: {stats['total']} 个 Key\n"
                        msg += f"成功: {stats['success']} 个\n"
                        msg += f"失败: {stats['failed']} 个"
                        
                        if stats['success'] == stats['total']:
                            messagebox.showinfo("批量验证结果", msg)
                        else:
                            messagebox.showwarning("批量验证结果", msg)
                
                self.root.after(0, show_result)

            except Exception as e:
                self.root.after(0, lambda: self.status_label.configure(
                    text=f"验证出错: {str(e)}",
                    text_color="#e63946"
                ))
                self.root.after(0, lambda: self.validate_btn.configure(state="normal", text="验证 API Key"))
                self.root.after(0, lambda: messagebox.showerror("验证错误", f"验证过程中发生错误:\n{str(e)}"))

        threading.Thread(target=validate_thread, daemon=True).start()

    def auto_detect_and_validate(self):
        """自动检测 API Key 提供商并验证（支持多行批量）"""
        api_keys = self.get_api_keys()

        if not api_keys:
            self.status_label.configure(text="请输入 API Key", text_color="#e63946")
            messagebox.showwarning("输入提示", "请输入 API Key 后再进行自动识别验证\n\n支持每行输入一个 Key，批量验证")
            return

        # 如果有多个 Key，提示用户确认
        if len(api_keys) > 1:
            confirm = messagebox.askyesno(
                "批量验证确认",
                f"检测到 {len(api_keys)} 个 API Key\n\n"
                f"将对每个 Key 自动识别提供商并验证\n"
                f"是否开始批量验证？"
            )
            if not confirm:
                return

        # 先检测第一个 Key 的可能提供商（用于显示）
        detected_provider, confidence, description = detect_provider(api_keys[0])

        # 显示检测结果
        self.detect_result_label.configure(text=f"检测: {description}")

        if detected_provider and confidence == "high":
            self.status_label.configure(
                text=f"识别为 {detected_provider}，正在验证 {len(api_keys)} 个 Key...",
                text_color="#f4a261"
            )
        else:
            self.status_label.configure(
                text=f"正在自动识别验证 {len(api_keys)} 个 Key...",
                text_color="#f4a261"
            )

        # 禁用按钮
        self.auto_validate_btn.configure(state="disabled", text="验证中...")
        self.validate_btn.configure(state="disabled")

        def auto_validate_thread():
            stats = {"total": len(api_keys), "success": 0, "failed": 0, "results": []}
            
            try:
                for api_key in api_keys:
                    # 定义进度回调
                    def progress_callback(provider, status):
                        self.root.after(0, lambda: self.status_label.configure(
                            text=f"正在验证 {provider}...",
                            text_color="#f4a261"
                        ))

                    # 执行自动验证
                    results = auto_validate(api_key, progress_callback)

                    if not results:
                        # 创建失败结果
                        error_result = ValidationResult(
                            provider="未知",
                            model="",
                            is_valid=False,
                            message="自动验证失败，无法识别提供商",
                            response_time=0,
                            timestamp=datetime.now().isoformat()
                        )
                        self.results.append(error_result)
                        stats["results"].append(error_result)
                        stats["failed"] += 1
                        self.root.after(0, lambda r=error_result: self.display_result(r))
                        continue

                    # 找出有效的结果
                    valid_results = [r for r in results if r.is_valid]

                    # 添加所有结果到列表并显示
                    for result in results:
                        self.results.append(result)
                        stats["results"].append(result)
                        self.root.after(0, lambda r=result: self.display_result(r))

                    # 更新统计
                    if valid_results:
                        stats["success"] += 1
                    else:
                        stats["failed"] += 1

                # 更新最终状态
                if stats['success'] > 0:
                    self.root.after(0, lambda: self.status_label.configure(
                        text=f"验证成功: {stats['success']}/{stats['total']} 个 Key 有效",
                        text_color="#2a9d8f"
                    ))
                    
                    # 成功弹窗
                    msg = f"✅ 自动识别验证完成\n\n"
                    msg += f"总计: {stats['total']} 个 Key\n"
                    msg += f"成功: {stats['success']} 个\n"
                    msg += f"失败: {stats['failed']} 个"
                    
                    if stats['success'] == stats['total']:
                        self.root.after(0, lambda: messagebox.showinfo("自动验证结果", msg))
                    else:
                        self.root.after(0, lambda: messagebox.showwarning("自动验证结果", msg))
                else:
                    self.root.after(0, lambda: self.status_label.configure(
                        text="所有 Key 验证均失败，请检查 Key 是否正确",
                        text_color="#e63946"
                    ))
                    
                    # 失败弹窗
                    msg = f"❌ 自动识别验证失败\n\n"
                    msg += f"尝试验证了 {stats['total']} 个 Key 均失败\n"
                    msg += f"建议:\n"
                    msg += f"  • 检查 API Key 是否正确\n"
                    msg += f"  • 手动选择提供商后验证\n"
                    msg += f"  • 检查网络连接是否正常"
                    self.root.after(0, lambda: messagebox.showerror("自动验证结果", msg))

            except Exception as e:
                self.root.after(0, lambda: self.status_label.configure(
                    text=f"自动验证出错: {str(e)}",
                    text_color="#e63946"
                ))
                self.root.after(0, lambda: messagebox.showerror("错误", f"验证过程中发生错误:\n{str(e)}"))
            finally:
                self.root.after(0, lambda: self.auto_validate_btn.configure(
                    state="normal", text="自动识别并验证"
                ))
                self.root.after(0, lambda: self.validate_btn.configure(state="normal"))

        threading.Thread(target=auto_validate_thread, daemon=True).start()

    def display_result(self, result: ValidationResult):
        """显示验证结果"""
        # 创建结果卡片
        card = ctk.CTkFrame(self.result_frame)
        card.pack(fill="x", pady=5, padx=5)

        # 设置背景颜色
        if result.is_valid:
            border_color = "#2a9d8f"
        else:
            border_color = "#e63946"

        # 提供商和状态
        header_frame = ctk.CTkFrame(card, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=(10, 5))

        provider_label = ctk.CTkLabel(
            header_frame,
            text=result.provider,
            font=ctk.CTkFont(size=16, weight="bold")
        )
        provider_label.pack(side="left")

        status_label = ctk.CTkLabel(
            header_frame,
            text="有效" if result.is_valid else "无效",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#2a9d8f" if result.is_valid else "#e63946"
        )
        status_label.pack(side="right")

        # 详细信息
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(fill="x", padx=10, pady=5)

        # 消息
        message_label = ctk.CTkLabel(
            info_frame,
            text=result.message,
            font=ctk.CTkFont(size=13),
            wraplength=500,
            justify="left"
        )
        message_label.pack(anchor="w")

        # 响应时间和时间戳
        meta_frame = ctk.CTkFrame(card, fg_color="transparent")
        meta_frame.pack(fill="x", padx=10, pady=(5, 10))

        time_label = ctk.CTkLabel(
            meta_frame,
            text=f"响应时间: {result.response_time:.2f}s",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        time_label.pack(side="left")

        timestamp_label = ctk.CTkLabel(
            meta_frame,
            text=result.timestamp.split('.')[0].replace('T', ' '),
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        timestamp_label.pack(side="right")

        # 详细信息（如果有）
        if result.details:
            details_text = ""
            if "available_models" in result.details:
                models = result.details["available_models"]
                details_text = f"可用模型: {', '.join(models[:5])}"
                if len(models) > 5:
                    details_text += f" 等 {len(models)} 个"
            elif "models" in result.details:
                models = result.details["models"]
                details_text = f"模型: {', '.join(models[:3])}"
                if len(models) > 3:
                    details_text += f" 等 {len(models)} 个"
            elif "deployments" in result.details:
                deployments = result.details["deployments"]
                details_text = f"部署: {', '.join(deployments[:3])}"
                if len(deployments) > 3:
                    details_text += f" 等 {len(deployments)} 个"
            elif "username" in result.details:
                details_text = f"用户名: {result.details['username']}"

            if details_text:
                details_label = ctk.CTkLabel(
                    card,
                    text=details_text,
                    font=ctk.CTkFont(size=11),
                    text_color="#a8dadc"
                )
                details_label.pack(anchor="w", padx=10, pady=(0, 10))

    def export_json(self):
        """导出结果为 JSON"""
        if not self.results:
            self.status_label.configure(text="没有结果可导出", text_color="#f4a261")
            messagebox.showwarning("导出失败", "没有验证结果可导出\n\n请先进行 API Key 验证")
            return

        # 询问是否只导出成功的记录
        export_valid_only = messagebox.askyesno(
            "导出选项",
            "是否只导出验证成功的 API Key？\n\n"
            "选择「是」: 只导出有效的 Key\n"
            "选择「否」: 导出所有验证结果",
            icon='question'
        )

        # 根据选择筛选结果
        if export_valid_only:
            results_to_export = [r for r in self.results if r.is_valid]
            if not results_to_export:
                messagebox.showwarning("导出失败", "没有验证成功的记录可导出")
                return
        else:
            results_to_export = self.results

        filename = f"api_validation_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        data = []
        for result in results_to_export:
            data.append({
                "provider": result.provider,
                "model": result.model,
                "is_valid": result.is_valid,
                "message": result.message,
                "response_time": result.response_time,
                "timestamp": result.timestamp,
                "details": result.details
            })

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        self.status_label.configure(text=f"已导出到 {filename}", text_color="#2a9d8f")
        
        # 成功弹窗
        valid_count = sum(1 for r in results_to_export if r.is_valid)
        msg = f"✅ 导出成功\n\n"
        msg += f"格式: JSON\n"
        msg += f"文件名: {filename}\n"
        msg += f"记录数: {len(results_to_export)} 条\n"
        if export_valid_only:
            msg += f"筛选: 仅验证成功\n"
        msg += f"路径: {os.path.abspath(filename)}"
        messagebox.showinfo("导出成功", msg)

    def export_csv(self):
        """导出结果为 CSV"""
        if not self.results:
            self.status_label.configure(text="没有结果可导出", text_color="#f4a261")
            messagebox.showwarning("导出失败", "没有验证结果可导出\n\n请先进行 API Key 验证")
            return

        # 询问是否只导出成功的记录
        export_valid_only = messagebox.askyesno(
            "导出选项",
            "是否只导出验证成功的 API Key？\n\n"
            "选择「是」: 只导出有效的 Key\n"
            "选择「否」: 导出所有验证结果",
            icon='question'
        )

        # 根据选择筛选结果
        if export_valid_only:
            results_to_export = [r for r in self.results if r.is_valid]
            if not results_to_export:
                messagebox.showwarning("导出失败", "没有验证成功的记录可导出")
                return
        else:
            results_to_export = self.results

        filename = f"api_validation_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        with open(filename, 'w', encoding='utf-8-sig') as f:
            f.write("提供商,模型,状态,消息,响应时间(s),时间戳\n")
            for result in results_to_export:
                status = "有效" if result.is_valid else "无效"
                f.write(f"{result.provider},{result.model},{status},{result.message},{result.response_time:.2f},{result.timestamp}\n")

        self.status_label.configure(text=f"已导出到 {filename}", text_color="#2a9d8f")
        
        # 成功弹窗
        msg = f"✅ 导出成功\n\n"
        msg += f"格式: CSV\n"
        msg += f"文件名: {filename}\n"
        msg += f"记录数: {len(results_to_export)} 条\n"
        if export_valid_only:
            msg += f"筛选: 仅验证成功\n"
        msg += f"路径: {os.path.abspath(filename)}"
        messagebox.showinfo("导出成功", msg)

    def clear_results(self):
        """清空结果"""
        if not self.results:
            messagebox.showinfo("清空结果", "当前没有验证结果")
            return
            
        count = len(self.results)
        self.results.clear()
        for widget in self.result_frame.winfo_children():
            widget.destroy()
        self.status_label.configure(text="结果已清空", text_color="gray")
        
        # 成功弹窗
        msg = f"✅ 清空成功\n\n"
        msg += f"已清除 {count} 条验证结果"
        messagebox.showinfo("清空结果", msg)

    def run(self):
        """运行应用"""
        self.root.mainloop()


def main():
    """主函数"""
    app = ApiKeyValidatorApp()
    app.run()


if __name__ == "__main__":
    main()
