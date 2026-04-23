import subprocess
import os
import sys


def run_pipeline():
    """
    主函数：按顺序执行四个本地脚本，如果任何一个失败则终止执行
    
    Returns:
        str: 最终生成的 Excel 文件绝对路径
    
    Raises:
        RuntimeError: 当任何一个脚本执行失败时
    """
    # 定义要执行的脚本列表
    scripts = [
        "module_1_cleaner.py",
        "module_2_grouper.py", 
        "module_3_ai_agent.py",
        "module_4_exporter.py"
    ]
    
    # 获取当前工作目录
    current_dir = os.getcwd()
    
    try:
        # 按顺序执行每个脚本
        for script in scripts:
            print(f"正在执行: {script}")
            
            # 使用 subprocess.run 执行脚本
            result = subprocess.run(
                [sys.executable, script],
                cwd=current_dir,
                capture_output=True,
                text=True,
                check=False  # 我们手动检查返回码
            )
            
            # 检查执行结果
            if result.returncode != 0:
                error_msg = f"脚本 {script} 执行失败！返回码: {result.returncode}"
                if result.stderr:
                    error_msg += f"\n错误信息: {result.stderr}"
                raise RuntimeError(error_msg)
            
            print(f"脚本 {script} 执行成功")
        
        # 所有脚本执行成功，返回 Excel 文件路径
        excel_file = os.path.join(current_dir, "temp_data", "最终备课报告_全量综合诊断.xlsx")
        
        # 检查文件是否存在
        if not os.path.exists(excel_file):
            print(f"警告: 预期的 Excel 文件 {excel_file} 不存在")
        
        return excel_file
        
    except Exception as e:
        print(f"执行过程中发生错误: {e}")
        raise


if __name__ == "__main__":
    try:
        result_path = run_pipeline()
        print(f"\n所有脚本执行成功！生成的 Excel 文件路径: {result_path}")
    except RuntimeError as e:
        print(f"\n执行失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n未知错误: {e}")
        sys.exit(1)