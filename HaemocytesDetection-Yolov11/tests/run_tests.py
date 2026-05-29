"""
自动化闭环测试脚本 - 智能血细胞检测系统
"""
import sys
import os
import time

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

passed = 0
failed = 0
failures = []


def check(description, condition, details=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {description}")
    else:
        failed += 1
        msg = f"  [FAIL] {description} — {details}"
        print(msg)
        failures.append(msg)


def run_tests():
    global passed, failed
    print("=" * 60)
    print("智能血细胞检测系统 - 自动化测试")
    print("=" * 60)

    # ── 测试1：生成测试资源 ──
    print("\n── 1. 测试资源生成 ──")
    import cv2
    import numpy as np

    os.makedirs("test_assets/test_folder_images", exist_ok=True)

    # 生成测试图片
    simg = np.random.randint(0, 255, (300, 400, 3), dtype=np.uint8)
    cv2.rectangle(simg, (100, 80), (250, 220), (0, 0, 255), 3)
    cv2.putText(simg, "Test Cell", (120, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.imwrite("test_assets/test_cell_image.png", simg)
    check("生成测试图片 test_cell_image.png", os.path.exists("test_assets/test_cell_image.png"))

    # 生成测试视频
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    vout = cv2.VideoWriter("test_assets/test_cell_video.mp4", fourcc, 10, (400, 300))
    for i in range(20):
        frame = np.random.randint(0, 255, (300, 400, 3), dtype=np.uint8)
        cv2.circle(frame, (200 + i * 5, 150), 40, (0, 200, 0), 2)
        vout.write(frame)
    vout.release()
    check("生成测试视频 test_cell_video.mp4", os.path.exists("test_assets/test_cell_video.mp4"))

    # 生成测试文件夹图片
    for i in range(5):
        fimg = np.random.randint(0, 255, (200, 250, 3), dtype=np.uint8)
        cv2.circle(fimg, (125, 100), 30 + i * 10, (255, 0, 0), 2)
        cv2.imwrite(f"test_assets/test_folder_images/cell_{i:02d}.png", fimg)
    check("生成测试文件夹图片", len(os.listdir("test_assets/test_folder_images")) >= 5)

    # ── 测试2：backend/detector.py ──
    print("\n── 2. backend/detector.py ──")
    from backend.detector import Detector
    d = Detector()
    check("Detector 初始化", d is not None)
    check("初始状态 model_loaded=False", not d.model_loaded)

    img = cv2.imread("test_assets/test_cell_image.png")
    check("读取测试图片", img is not None)

    result, dets, elapsed = d.detect_image(img, source_path="test_assets/test_cell_image.png", task_type="image")
    check("detect_image 返回 result", result is not None)
    check("detect_image 返回 detections", isinstance(dets, list))
    check("detect_image 有检测结果", len(dets) > 0)
    check("detect_image 耗时 > 0", elapsed >= 0)
    check("每条 detection 有 class_name", all("class_name" in d for d in dets))
    check("每条 detection 有 confidence", all("confidence" in d for d in dets))
    check("每条 detection 有 bbox", all("bbox" in d for d in dets))
    check("detection bbox 是4个值", all(len(d["bbox"]) == 4 for d in dets))

    stats = d.get_statistics()
    check("get_statistics 返回 dict", isinstance(stats, dict))
    check("统计含检测目标总数", "检测目标总数" in stats)

    records = d.get_records()
    check("get_records 返回 list", isinstance(records, list))
    check("有检测记录", len(records) > 0)

    # 测试模型加载失败不崩溃
    ok, msg = d.load_model("/nonexistent/path.pt")
    check("加载不存在模型不崩溃 (返回 False)", not ok)

    d.reset_statistics()
    check("reset_statistics 后 records 为空", len(d.get_records()) == 0)

    # ── 测试3：backend/detection_service.py ──
    print("\n── 3. backend/detection_service.py ──")
    from backend.detection_service import DetectionService
    ds = DetectionService(d)
    check("DetectionService 初始化", ds is not None)

    # ── 测试4：backend/statistics_service.py ──
    print("\n── 4. backend/statistics_service.py ──")
    from backend.statistics_service import StatisticsService
    ss = StatisticsService(d)
    check("StatisticsService 初始化", ss is not None)

    # 先做一次检测产生数据
    d.detect_image(img, source_path="test.png", task_type="image")
    d.stats["video_frame_count"] += 1
    d.stats["task_type_counts"]["video"] = 1
    d.detect_image(img, source_path="test2.png", task_type="folder")

    names, values, title = ss.get_chart_data_bar()
    check("柱状图数据有类别名", len(names) > 0)

    labels, values2, title2 = ss.get_chart_data_pie()
    check("饼图数据有标签", len(labels) > 0)

    x, y, title3 = ss.get_chart_data_line()
    check("折线图数据有检测序号", len(x) > 0)

    confs, _, _ = ss.get_chart_data_confidence()
    check("置信度数据非空", len(confs) > 0)

    check("is_empty() 返回 False", not ss.is_empty())
    ss.clear()
    check("clear() 后 is_empty() 返回 True", ss.is_empty())

    # ── 测试5：backend/export_service.py ──
    print("\n── 5. backend/export_service.py ──")
    d.reset_statistics()
    d.detect_image(img, source_path="test_export.png", task_type="image")
    from backend.export_service import ExportService
    es = ExportService(d)
    check("ExportService 初始化", es is not None)

    # CSV
    ok, path = es.export_csv()
    check(f"CSV 导出成功", ok and os.path.exists(path))
    # JSON
    ok, path = es.export_json()
    check(f"JSON 导出成功", ok and os.path.exists(path))
    # Excel
    try:
        import openpyxl
        ok, path = es.export_excel()
        check(f"Excel 导出成功 (openpyxl 可用)", ok)
    except ImportError:
        ok, msg = es.export_excel()
        check(f"Excel 导出提示暂不可用", not ok and "openpyxl" in msg)

    # 无数据时不崩溃
    d.reset_statistics()
    es2 = ExportService(d)
    ok, msg = es2.export_csv()
    check("无数据时 export_csv 不崩溃", not ok)

    # ── 测试6：检测图片结果保存 ──
    print("\n── 6. 检测结果保存 ──")
    d.reset_statistics()
    img2 = cv2.imread("test_assets/test_cell_image.png")
    result, dets, elapsed = d.detect_image(img2, source_path="test_assets/test_cell_image.png", task_type="image")
    d.stats["image_count"] += 1
    os.makedirs("results/image_results", exist_ok=True)
    out_path = os.path.join("results", "image_results", "detected_test_cell_image.png")
    cv2.imwrite(out_path, result)
    check("图片检测结果已保存", os.path.exists(out_path))

    # ── 测试7：批量检测 ──
    print("\n── 7. 批量检测 ──")
    d.stats["batch_image_count"] = 0
    folder_path = "test_assets/test_folder_images"
    output_dir = "results/folder_results"
    os.makedirs(output_dir, exist_ok=True)
    count = 0
    for fname in sorted(os.listdir(folder_path)):
        fpath = os.path.join(folder_path, fname)
        fimg = cv2.imread(fpath)
        if fimg is not None:
            result, dets, _ = d.detect_image(fimg, source_path=fpath, task_type="folder")
            d.stats["batch_image_count"] += 1
            cv2.imwrite(os.path.join(output_dir, f"detected_{fname}"), result)
            count += 1
    check(f"批量检测完成 ({count} 张)", count >= 5)
    check("批量检测结果保存", len(os.listdir(output_dir)) >= 5)

    # ── 测试8：文件存在性 ──
    print("\n── 8. 关键文件检查 ──")
    required_files = [
        "main.py",
        "frontend/main_window.py",
        "frontend/styles/app_style.qss",
        "frontend/widgets/image_viewer.py",
        "frontend/widgets/video_player.py",
        "frontend/widgets/detection_panel.py",
        "frontend/widgets/batch_panel.py",
        "frontend/widgets/statistics_panel.py",
        "frontend/widgets/export_panel.py",
        "frontend/widgets/device_panel.py",
        "backend/detector.py",
        "backend/detection_service.py",
        "backend/statistics_service.py",
        "backend/export_service.py",
        "backend/camera_service.py",
        "backend/motor_service.py",
        "backend/image_process_service.py",
        "cameraControl.py",
        "motor.py",
        "imageProcess.py",
        "image.py",
        "requirements.txt",
        "README_RUN.md",
        "cleanup_report.md",
    ]
    for f in required_files:
        check(f"文件存在: {f}", os.path.exists(f))

    # ── 测试9：QSS 文件存在并有效 ──
    print("\n── 9. QSS 样式文件 ──")
    qss_path = "frontend/styles/app_style.qss"
    check("QSS 文件存在", os.path.exists(qss_path))
    if os.path.exists(qss_path):
        with open(qss_path, "r", encoding="utf-8") as f:
            content = f.read()
        check("QSS 包含字体设置", "font-family" in content)
        check("QSS 包含 ControlCard 样式", "ControlCard" in content)
        check("QSS 包含 PrimaryButton 样式", "PrimaryButton" in content)
        check("QSS 包含 RightControlTabs 样式", "RightControlTabs" in content)
        check("QSS 包含状态栏样式", "StatusBar" in content)

    # ── 测试10：占位检测导出标记 ──
    print("\n── 10. fallback 标记 ──")
    d.reset_statistics()
    d.detect_image(img, source_path="fallback_test.png", task_type="image")
    records = d.get_records()
    if records:
        check("fallback 检测记录标记 fallback=True", records[0].get("fallback", False) == True)

    # ── 测试11：DrawResults ──
    print("\n── 11. draw_results ──")
    test_image = np.zeros((200, 200, 3), dtype=np.uint8)
    test_dets = [{"class_name": "RBC", "confidence": 0.9, "bbox": [50, 50, 100, 100]}]
    drawn = d.draw_results(test_image, test_dets)
    check("draw_results 返回图像", drawn is not None)
    check("draw_results 尺寸保持一致", drawn.shape == test_image.shape)

    # ── 结果输出 ──
    print("\n" + "=" * 60)
    total = passed + failed
    print(f"测试完成: {passed}/{total} 通过, {failed} 失败")
    if failures:
        print("\n失败详情:")
        for f in failures:
            print(f)
    print("=" * 60)
    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
