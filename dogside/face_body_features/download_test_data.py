#!/usr/bin/env python3
"""
自动下载测试用的人脸数据集。

数据源:
  1. AT&T (ORL) 人脸库: 40人 × 10张, 多角度多表情, ~4MB
  2. LFW 采样: 从 LFW 取多人多角度子集

用法:
  python3 download_test_data.py
"""
import os
import sys
import tarfile
import zipfile
import urllib.request
import shutil

import cv2
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
TEST_DIR = os.path.join(DATA_DIR, "test_faces")


def download_file(url: str, save_path: str, desc: str = ""):
    """下载文件，带进度显示。"""
    print(f"  下载: {desc or url}")
    try:
        urllib.request.urlretrieve(
            url, save_path,
            reporthook=lambda count, block_size, total_size: None,
        )
        return True
    except Exception as e:
        print(f"  下载失败: {e}")
        if os.path.exists(save_path):
            os.remove(save_path)
        return False


def download_att():
    """下载 AT&T (ORL) 人脸数据库 — 40人 × 10张, ~4MB。"""
    att_dir = os.path.join(TEST_DIR, "att")
    if os.path.exists(att_dir) and len(os.listdir(att_dir)) > 0:
        print("  AT&T 数据已存在，跳过")
        return att_dir

    os.makedirs(att_dir, exist_ok=True)
    zip_path = os.path.join(DATA_DIR, "att_faces.zip")

    # AT&T 多个镜像
    urls = [
        "https://git-disi.github.io/unical-ts/gitbook-TheMLbook/att-faces-database.zip",
        "https://www.cl.cam.ac.uk/research/dtg/attarchive/pub/data/att_faces.zip",
    ]

    downloaded = False
    for url in urls:
        if download_file(url, zip_path, "AT&T Face Database (~4MB)"):
            downloaded = True
            break

    if not downloaded:
        print("  AT&T 下载失败，尝试替代方案...")
        return _generate_synthetic_faces(att_dir)

    # 解压
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(att_dir)
        print(f"  解压完成: {att_dir}")
    except Exception as e:
        print(f"  解压失败: {e}")
        os.remove(zip_path)
        return _generate_synthetic_faces(att_dir)

    os.remove(zip_path)

    # 整理目录结构: att/s1/1.pgm → att/person_01/1.pgm
    _reorganize_att(att_dir)
    return att_dir


def _reorganize_att(base_dir: str):
    """将 AT&T 的 s1..s40 重命名为 person_01..person_40。"""
    for d in sorted(os.listdir(base_dir)):
        old = os.path.join(base_dir, d)
        if not os.path.isdir(old):
            continue
        if d.startswith('s') and d[1:].isdigit():
            num = int(d[1:])
            new = os.path.join(base_dir, f"person_{num:02d}")
            if not os.path.exists(new):
                os.rename(old, new)
    count = sum(1 for d in os.listdir(base_dir)
                if os.path.isdir(os.path.join(base_dir, d)))
    print(f"  AT&T: {count} 个人的照片")


def download_lfw_sample():
    """下载 LFW 数据集并采样。"""
    lfw_dir = os.path.join(TEST_DIR, "lfw_sample")
    if os.path.exists(lfw_dir) and len(os.listdir(lfw_dir)) > 0:
        print("  LFW 采样数据已存在，跳过")
        return lfw_dir

    os.makedirs(lfw_dir, exist_ok=True)
    tar_path = os.path.join(DATA_DIR, "lfw.tgz")

    urls = [
        "http://vis-www.cs.umass.edu/lfw/lfw-funneled.tar.gz",
        "http://download.cdn.yandex.net/mystem/lfw-funneled.tar.gz",
    ]

    downloaded = False
    for url in urls:
        if download_file(url, tar_path, f"LFW funneled (~170MB)"):
            downloaded = True
            break

    if not downloaded:
        print("  LFW 下载失败，尝试小规模替代...")
        return _download_lfw_from_kaggle(lfw_dir)

    # 解压并采样: 取照片 >= 20 张的人
    print("  解压中...")
    with tarfile.open(tar_path, 'r:gz') as tar:
        tar.extractall(lfw_dir)

    os.remove(tar_path)

    # 找到实际图片目录
    lfw_root = lfw_dir
    for item in os.listdir(lfw_dir):
        item_path = os.path.join(lfw_dir, item)
        if os.path.isdir(item_path) and not item.startswith('.'):
            subdirs = [d for d in os.listdir(item_path)
                       if os.path.isdir(os.path.join(item_path, d))]
            if len(subdirs) > 10:
                lfw_root = item_path
                break

    # 采样: 取照片 >= 20 张的人（约 60 人）
    sampled = _sample_lfw(lfw_root, lfw_dir, min_photos=20, max_people=20)
    if not sampled:
        # 降低要求
        sampled = _sample_lfw(lfw_root, lfw_dir, min_photos=5, max_people=20)

    return lfw_dir


def _sample_lfw(src_root: str, dest_root: str, min_photos: int = 20, max_people: int = 20):
    """从 LFW 中采样有足够照片的人。"""
    people = []
    for name in sorted(os.listdir(src_root)):
        pdir = os.path.join(src_root, name)
        if not os.path.isdir(pdir):
            continue
        count = len([f for f in os.listdir(pdir)
                     if f.lower().endswith(('.jpg', '.png'))])
        if count >= min_photos:
            people.append((name, count))

    people.sort(key=lambda x: -x[1])
    people = people[:max_people]

    if not people:
        return False

    # 复制到目标目录
    clean_dir = os.path.join(dest_root, "sampled")
    os.makedirs(clean_dir, exist_ok=True)

    for name, count in people:
        src = os.path.join(src_root, name)
        dst = os.path.join(clean_dir, name.replace(" ", "_"))
        if os.path.exists(dst):
            continue
        shutil.copytree(src, dst)
        print(f"    {name}: {count} 张")

    # 删除原始解压目录
    for item in os.listdir(dest_root):
        item_path = os.path.join(dest_root, item)
        if os.path.isdir(item_path) and item != "sampled":
            shutil.rmtree(item_path, ignore_errors=True)

    print(f"  LFW 采样: {len(people)} 个人")
    return True


def _download_lfw_from_kaggle(dest_dir: str):
    """替代方案：从 sklearn 下载 LFW。"""
    print("  尝试通过 sklearn 下载 LFW 子集...")
    try:
        from sklearn.datasets import fetch_lfw_people
        lfw = fetch_lfw_people(min_faces_per_person=20, resize=1.0,
                               color=True, download_if_missing=True)
        sampled_dir = os.path.join(dest_dir, "sampled")
        os.makedirs(sampled_dir, exist_ok=True)

        for i, name in enumerate(lfw.target_names):
            person_dir = os.path.join(sampled_dir, name.replace(" ", "_"))
            os.makedirs(person_dir, exist_ok=True)
            indices = np.where(lfw.target == i)[0]
            for j, idx in enumerate(indices[:10]):  # 每人最多10张
                img = lfw.images[idx]
                if img.ndim == 3:
                    img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                else:
                    img_bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                cv2.imwrite(os.path.join(person_dir, f"{j:03d}.jpg"), img_bgr)
            print(f"    {name}: {min(len(indices), 10)} 张")

        print(f"  sklearn LFW: {len(lfw.target_names)} 个人")
        return dest_dir
    except Exception as e:
        print(f"  sklearn 下载也失败: {e}")
        return _generate_synthetic_faces(dest_dir)


def _generate_synthetic_faces(dest_dir: str):
    """最终备选：用 OpenCV 生成合成人脸测试数据。"""
    print("  所有下载源失败，生成合成测试人脸...")
    synth_dir = os.path.join(dest_dir, "synthetic")
    os.makedirs(synth_dir, exist_ok=True)

    np.random.seed(42)
    for person_id in range(10):
        person_dir = os.path.join(synth_dir, f"person_{person_id:02d}")
        os.makedirs(person_dir, exist_ok=True)

        # 每人一个基础肤色
        base_skin = np.array([180 + np.random.randint(-30, 30),
                              140 + np.random.randint(-30, 30),
                              120 + np.random.randint(-30, 30)])

        for photo_id in range(5):
            img = np.random.randint(20, 40, (250, 250, 3), dtype=np.uint8)

            # 脸部椭圆
            center = (125 + np.random.randint(-10, 10),
                      120 + np.random.randint(-10, 10))
            skin = base_skin + np.random.randint(-20, 20, 3)
            skin = np.clip(skin, 0, 255).astype(np.uint8)
            cv2.ellipse(img, center, (60 + np.random.randint(-10, 10),
                                       75 + np.random.randint(-10, 10)),
                        np.random.randint(-15, 15), 0, 360, tuple(skin), -1)

            # 眼睛
            eye_y = center[1] - 15 + np.random.randint(-5, 5)
            for ex in [-20, 20]:
                cv2.circle(img, (center[0] + ex, eye_y), 6, (255, 255, 255), -1)
                cv2.circle(img, (center[0] + ex + np.random.randint(-2, 3), eye_y), 3, (30, 30, 30), -1)

            # 鼻子
            cv2.circle(img, (center[0], center[1] + 10), 3,
                       tuple(np.clip(skin - 30, 0, 255).astype(int)), -1)

            # 嘴
            cv2.ellipse(img, (center[0], center[1] + 30),
                        (15, 5), 0, 0, 360,
                        tuple(np.clip(skin - 50, 0, 255).astype(int)), -1)

            # 头发
            hair_color = tuple(np.random.randint(20, 80, 3).astype(int))
            cv2.ellipse(img, (center[0], center[1] - 50), (70, 35), 0, 180, 360, hair_color, -1)

            # 噪声
            noise = np.random.normal(0, 8, img.shape).astype(np.int16)
            img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

            cv2.imwrite(os.path.join(person_dir, f"{photo_id:03d}.jpg"), img)

    print(f"  合成数据: 10 人 × 5 张")
    return dest_dir


def register_test_faces():
    """将下载的人脸数据注册到白名单。"""
    from whitelist_db import WhitelistDB
    from face_embedding import FaceEmbeddingExtractor

    face_db = os.path.join(DATA_DIR, "face_whitelist.json")
    body_db = os.path.join(DATA_DIR, "body_whitelist.json")
    model_path = os.path.join(os.path.dirname(__file__), "models", "w600k_r50.onnx")

    ext = FaceEmbeddingExtractor(model_path, face_db, use_gpu=False)
    db = WhitelistDB(face_db, body_db)
    db.load()

    # 扫描测试数据目录
    total_registered = 0
    for dataset_dir in os.listdir(TEST_DIR):
        dataset_path = os.path.join(TEST_DIR, dataset_dir)
        if not os.path.isdir(dataset_path):
            continue

        # 递归找 person 目录
        person_dirs = []
        for root, dirs, files in os.walk(dataset_path):
            jpgs = [f for f in files if f.lower().endswith(('.jpg', '.png', '.pgm'))]
            if len(jpgs) >= 2:  # 至少2张照片才算有效
                person_dirs.append(root)

        for person_path in sorted(person_dirs):
            person_name = os.path.basename(person_path)

            # 跳过已注册的人
            if person_name in db.list_names():
                continue

            embeddings = []
            for fname in sorted(os.listdir(person_path)):
                if not fname.lower().endswith(('.jpg', '.jpeg', '.png', '.pgm')):
                    continue
                img = cv2.imread(os.path.join(person_path, fname))
                if img is None:
                    # pgm 灰度图
                    img_raw = cv2.imread(os.path.join(person_path, fname),
                                         cv2.IMREAD_GRAYSCALE)
                    if img_raw is not None:
                        img = cv2.cvtColor(img_raw, cv2.COLOR_GRAY2BGR)
                if img is None:
                    continue

                q, lm = ext.assess_quality(img)
                if q >= 0.3 and lm is not None:
                    aligned = ext.align_face(img, lm)
                    emb = ext.get_embedding(aligned)
                    embeddings.append(emb)

            if len(embeddings) >= 1:
                db.register_face(person_name, embeddings)
                total_registered += 1
                print(f"  注册: {person_name} ({len(embeddings)} 张人脸)")

    db.save()
    print(f"\n共注册 {total_registered} 个新人")
    print(f"白名单总人数: {len(db.list_names())}")


def main():
    print("=" * 50)
    print("  人脸测试数据下载 + 注册工具")
    print("=" * 50)

    os.makedirs(TEST_DIR, exist_ok=True)

    # 1. 下载 AT&T (小规模, 40人 × 10张)
    print("\n[1/3] 下载 AT&T 人脸库 (40人 × 10张, ~4MB)...")
    att_dir = download_att()

    # 2. 下载 LFW 采样 (大规模, 多人多角度)
    print("\n[2/3] 下载 LFW 采样数据 (多人多场景)...")
    lfw_dir = download_lfw_sample()

    # 3. 注册到白名单
    print("\n[3/3] 注册测试人脸到白名单...")
    register_test_faces()

    # 统计
    print("\n" + "=" * 50)
    print("  下载完成！数据统计:")
    print("=" * 50)

    for dataset in os.listdir(TEST_DIR):
        dpath = os.path.join(TEST_DIR, dataset)
        if not os.path.isdir(dpath):
            continue
        people = 0
        photos = 0
        for root, dirs, files in os.walk(dpath):
            jpgs = [f for f in files if f.lower().endswith(('.jpg', '.png', '.pgm'))]
            if jpgs:
                people += 1
                photos += len(jpgs)
        if people > 0:
            print(f"  {dataset}: {people} 人, {photos} 张照片")

    # 运行可视化测试
    print("\n运行可视化测试...")
    print("  python3 visual_test.py --test-dir data/test_faces")


if __name__ == "__main__":
    main()
