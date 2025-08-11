#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
翻译结果为空问题调试脚本
用于检查和诊断翻译过程中可能出现的"翻译结果为空"问题
"""

import os
import sys
import json
import traceback
from typing import Dict, Any, List

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.translator_factory import TranslatorManager
from utils.config import config

class TranslationDebugger:
    """翻译调试器"""
    
    def __init__(self):
        self.config = config.translator_config
        self.translator_manager = TranslatorManager(self.config)
        self.test_texts = [
            "Hello, world!",
            "This is a test.",
            "How are you?",
            "Good morning.",
            "Thank you very much.",
            "",  # 空文本测试
            "   ",  # 空白文本测试
            "A",  # 单字符测试
            "This is a very long text that should be translated properly to test the translation system's ability to handle longer content and ensure that it doesn't return empty results.",  # 长文本测试
            "🎉 Hello! 👋",  # 包含emoji的测试
            "Test\nwith\nnewlines",  # 包含换行符的测试
            "Test with special chars: @#$%^&*()",  # 包含特殊字符的测试
        ]
    
    def check_translator_availability(self) -> Dict[str, Any]:
        """检查所有翻译器的可用性"""
        print("=" * 60)
        print("检查翻译器可用性")
        print("=" * 60)
        
        results = {}
        for translator_type in ["ollama", "openai", "google"]:
            try:
                translator = self.translator_manager.get_translator(translator_type)
                if translator:
                    is_available = translator.is_available()
                    test_result = None
                    
                    if hasattr(translator, 'test_connection'):
                        test_result = translator.test_connection()
                    
                    results[translator_type] = {
                        "available": is_available,
                        "test_result": test_result,
                        "error": None
                    }
                    
                    print(f"✓ {translator_type}: {'可用' if is_available else '不可用'}")
                    if test_result:
                        print(f"  测试结果: {test_result.get('message', 'N/A')}")
                else:
                    results[translator_type] = {
                        "available": False,
                        "test_result": None,
                        "error": "无法创建翻译器实例"
                    }
                    print(f"✗ {translator_type}: 无法创建实例")
                    
            except Exception as e:
                results[translator_type] = {
                    "available": False,
                    "test_result": None,
                    "error": str(e)
                }
                print(f"✗ {translator_type}: 错误 - {e}")
        
        return results
    
    def test_single_translation(self, translator_type: str, text: str, target_language: str = "zh") -> Dict[str, Any]:
        """测试单个翻译"""
        try:
            translator = self.translator_manager.get_translator(translator_type)
            if not translator:
                return {
                    "success": False,
                    "error": "无法创建翻译器实例",
                    "original": text,
                    "translated": None,
                    "is_empty": True
                }
            
            if not translator.is_available():
                return {
                    "success": False,
                    "error": "翻译器不可用",
                    "original": text,
                    "translated": None,
                    "is_empty": True
                }
            
            # 执行翻译
            translated = translator.translate_text(text, target_language)
            
            # 检查结果
            is_empty = not translated or translated.strip() == ""
            is_same_as_original = translated == text
            
            return {
                "success": True,
                "error": None,
                "original": text,
                "translated": translated,
                "is_empty": is_empty,
                "is_same_as_original": is_same_as_original,
                "length_original": len(text) if text else 0,
                "length_translated": len(translated) if translated else 0
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "original": text,
                "translated": None,
                "is_empty": True,
                "traceback": traceback.format_exc()
            }
    
    def test_batch_translation(self, translator_type: str, texts: List[str], target_language: str = "zh") -> Dict[str, Any]:
        """测试批量翻译"""
        try:
            translator = self.translator_manager.get_translator(translator_type)
            if not translator:
                return {
                    "success": False,
                    "error": "无法创建翻译器实例",
                    "results": []
                }
            
            if not translator.is_available():
                return {
                    "success": False,
                    "error": "翻译器不可用",
                    "results": []
                }
            
            # 执行批量翻译
            translated_texts = translator.translate_batch(texts, target_language)
            
            # 分析结果
            results = []
            for i, (original, translated) in enumerate(zip(texts, translated_texts)):
                is_empty = not translated or translated.strip() == ""
                is_same_as_original = translated == original
                
                results.append({
                    "index": i,
                    "original": original,
                    "translated": translated,
                    "is_empty": is_empty,
                    "is_same_as_original": is_same_as_original
                })
            
            empty_count = sum(1 for r in results if r["is_empty"])
            same_count = sum(1 for r in results if r["is_same_as_original"])
            
            return {
                "success": True,
                "error": None,
                "results": results,
                "total_count": len(texts),
                "empty_count": empty_count,
                "same_count": same_count,
                "success_count": len(texts) - empty_count - same_count
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "results": [],
                "traceback": traceback.format_exc()
            }
    
    def run_comprehensive_test(self) -> Dict[str, Any]:
        """运行综合测试"""
        print("\n" + "=" * 60)
        print("开始综合翻译测试")
        print("=" * 60)
        
        all_results = {}
        
        # 检查翻译器可用性
        availability_results = self.check_translator_availability()
        all_results["availability"] = availability_results
        
        # 对每个可用的翻译器进行测试
        for translator_type in ["ollama", "openai", "google"]:
            if not availability_results.get(translator_type, {}).get("available", False):
                print(f"\n跳过 {translator_type} 翻译器测试（不可用）")
                continue
            
            print(f"\n" + "-" * 40)
            print(f"测试 {translator_type} 翻译器")
            print("-" * 40)
            
            translator_results = {
                "single_tests": [],
                "batch_test": None
            }
            
            # 单个翻译测试
            print("\n单个翻译测试:")
            for i, text in enumerate(self.test_texts):
                result = self.test_single_translation(translator_type, text)
                translator_results["single_tests"].append(result)
                
                status = "✓" if result["success"] and not result["is_empty"] else "✗"
                text_preview = text[:30] + "..." if len(text) > 30 else text
                text_preview = repr(text_preview)  # 显示特殊字符
                
                if result["success"]:
                    if result["is_empty"]:
                        print(f"  {status} 测试 {i+1}: {text_preview} -> 空结果")
                    elif result["is_same_as_original"]:
                        print(f"  {status} 测试 {i+1}: {text_preview} -> 未翻译")
                    else:
                        translated_preview = result["translated"][:30] + "..." if len(result["translated"]) > 30 else result["translated"]
                        print(f"  {status} 测试 {i+1}: {text_preview} -> {repr(translated_preview)}")
                else:
                    print(f"  {status} 测试 {i+1}: {text_preview} -> 错误: {result['error']}")
            
            # 批量翻译测试
            print("\n批量翻译测试:")
            batch_result = self.test_batch_translation(translator_type, self.test_texts[:5])  # 测试前5个
            translator_results["batch_test"] = batch_result
            
            if batch_result["success"]:
                print(f"  总数: {batch_result['total_count']}")
                print(f"  成功: {batch_result['success_count']}")
                print(f"  空结果: {batch_result['empty_count']}")
                print(f"  未翻译: {batch_result['same_count']}")
            else:
                print(f"  批量翻译失败: {batch_result['error']}")
            
            all_results[translator_type] = translator_results
        
        return all_results
    
    def analyze_empty_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """分析空结果的原因"""
        print("\n" + "=" * 60)
        print("空结果分析")
        print("=" * 60)
        
        analysis = {
            "common_issues": [],
            "translator_specific_issues": {},
            "recommendations": []
        }
        
        for translator_type, translator_results in results.items():
            if translator_type == "availability":
                continue
            
            print(f"\n{translator_type} 翻译器分析:")
            
            # 分析单个翻译测试
            single_tests = translator_results.get("single_tests", [])
            empty_tests = [t for t in single_tests if t.get("is_empty", False)]
            error_tests = [t for t in single_tests if not t.get("success", True)]
            
            issues = []
            
            if empty_tests:
                print(f"  发现 {len(empty_tests)} 个空结果:")
                for test in empty_tests:
                    original = test.get("original", "")
                    error = test.get("error", "")
                    if error:
                        print(f"    - '{original}' -> 错误: {error}")
                        issues.append(f"错误导致空结果: {error}")
                    else:
                        print(f"    - '{original}' -> 翻译为空")
                        issues.append("翻译结果为空但无错误")
            
            if error_tests:
                print(f"  发现 {len(error_tests)} 个错误:")
                for test in error_tests:
                    print(f"    - 错误: {test.get('error', 'Unknown')}")
                    issues.append(test.get('error', 'Unknown'))
            
            # 分析批量翻译测试
            batch_test = translator_results.get("batch_test")
            if batch_test and not batch_test.get("success", True):
                print(f"  批量翻译失败: {batch_test.get('error', 'Unknown')}")
                issues.append(f"批量翻译失败: {batch_test.get('error', 'Unknown')}")
            elif batch_test and batch_test.get("empty_count", 0) > 0:
                print(f"  批量翻译中有 {batch_test['empty_count']} 个空结果")
                issues.append(f"批量翻译空结果: {batch_test['empty_count']}")
            
            analysis["translator_specific_issues"][translator_type] = issues
        
        # 生成通用建议
        recommendations = []
        
        # 检查配置问题
        if not results.get("availability", {}).get("ollama", {}).get("available", False):
            recommendations.append("Ollama服务未运行或配置错误，请检查Ollama安装和配置")
        
        if not results.get("availability", {}).get("openai", {}).get("available", False):
            recommendations.append("OpenAI API配置错误，请检查API密钥和基础URL")
        
        if not results.get("availability", {}).get("google", {}).get("available", False):
            recommendations.append("Google翻译服务不可用，请检查网络连接")
        
        # 检查常见问题
        all_issues = []
        for issues in analysis["translator_specific_issues"].values():
            all_issues.extend(issues)
        
        if any("超时" in issue for issue in all_issues):
            recommendations.append("发现超时问题，建议启用GPU加速或使用更小的模型")
        
        if any("空结果" in issue for issue in all_issues):
            recommendations.append("发现空结果问题，可能是模型响应格式问题或文本清理过度")
        
        if any("API" in issue for issue in all_issues):
            recommendations.append("发现API问题，请检查网络连接和API配置")
        
        analysis["recommendations"] = recommendations
        
        print("\n推荐解决方案:")
        for i, rec in enumerate(recommendations, 1):
            print(f"  {i}. {rec}")
        
        return analysis
    
    def generate_report(self, results: Dict[str, Any], analysis: Dict[str, Any]) -> str:
        """生成详细报告"""
        report = []
        report.append("翻译结果为空问题诊断报告")
        report.append("=" * 50)
        report.append("")
        
        # 可用性摘要
        report.append("翻译器可用性:")
        availability = results.get("availability", {})
        for translator_type, status in availability.items():
            available = status.get("available", False)
            status_text = "✓ 可用" if available else "✗ 不可用"
            report.append(f"  {translator_type}: {status_text}")
            if not available and status.get("error"):
                report.append(f"    错误: {status['error']}")
        report.append("")
        
        # 测试结果摘要
        report.append("测试结果摘要:")
        for translator_type, translator_results in results.items():
            if translator_type == "availability":
                continue
            
            single_tests = translator_results.get("single_tests", [])
            total_tests = len(single_tests)
            empty_count = sum(1 for t in single_tests if t.get("is_empty", False))
            error_count = sum(1 for t in single_tests if not t.get("success", True))
            success_count = total_tests - empty_count - error_count
            
            report.append(f"  {translator_type}:")
            report.append(f"    总测试数: {total_tests}")
            report.append(f"    成功: {success_count}")
            report.append(f"    空结果: {empty_count}")
            report.append(f"    错误: {error_count}")
        report.append("")
        
        # 问题分析
        report.append("问题分析:")
        for translator_type, issues in analysis.get("translator_specific_issues", {}).items():
            if issues:
                report.append(f"  {translator_type}:")
                for issue in set(issues):  # 去重
                    report.append(f"    - {issue}")
        report.append("")
        
        # 推荐解决方案
        report.append("推荐解决方案:")
        for i, rec in enumerate(analysis.get("recommendations", []), 1):
            report.append(f"  {i}. {rec}")
        
        return "\n".join(report)

def main():
    """主函数"""
    print("翻译结果为空问题调试工具")
    print("正在检查翻译系统...")
    
    debugger = TranslationDebugger()
    
    try:
        # 运行综合测试
        results = debugger.run_comprehensive_test()
        
        # 分析结果
        analysis = debugger.analyze_empty_results(results)
        
        # 生成报告
        report = debugger.generate_report(results, analysis)
        
        # 保存报告
        report_file = "translation_debug_report.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"\n详细报告已保存到: {report_file}")
        
        # 保存详细结果（JSON格式）
        results_file = "translation_debug_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"详细结果已保存到: {results_file}")
        
    except Exception as e:
        print(f"调试过程中发生错误: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    main()