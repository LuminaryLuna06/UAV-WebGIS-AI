#!/usr/bin/env bash
# ==============================================================================
# OpenDroneMap (ODM) CLI Helper Script
# Chạy OpenDroneMap trực tiếp từ dòng lệnh để ghép ảnh thành ảnh trực giao TIFF
# ==============================================================================

set -e

print_help() {
    cat << 'EOF'
HƯỚNG DẪN SỬ DỤNG ODM CLI:
--------------------------------------------------------------------------------
Cú pháp:
  odm <đường_dẫn_thư_mục_dự_án> [tùy_chọn_odm_bổ_sung...]

Ví dụ:
  # Ghép ảnh trực giao cơ bản (ảnh nằm trong my_project/images/)
  odm /duong/dan/my_project

  # Ghép ảnh với độ phân giải 2 cm/pixel và tạo thêm DSM GeoTIFF:
  odm /duong/dan/my_project --orthophoto-resolution 2 --dsm

  # Xem tất cả các tùy chọn chi tiết của OpenDroneMap:
  odm --odm-help

Cấu trúc thư mục dữ liệu yêu cầu:
  <thư_mục_dự_án>/
  └── images/
      ├── DJI_0001.JPG
      ├── DJI_0002.JPG
      └── ...

Kết quả GeoTIFF sau khi chạy xong sẽ nằm tại:
  <thư_mục_dự_án>/odm_orthophoto/odm_orthophoto.tif
--------------------------------------------------------------------------------
EOF
}

if [ "$#" -eq 0 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
    print_help
    exit 0
fi

if [ "$1" = "--odm-help" ]; then
    docker run --rm opendronemap/odm:latest --help
    exit 0
fi

PROJECT_DIR="$1"
shift

# Chuyển sang đường dẫn tuyệt đối
if [ ! -d "$PROJECT_DIR" ]; then
    echo "Lỗi: Thư mục '$PROJECT_DIR' không tồn tại!"
    exit 1
fi

PROJECT_ABS="$(cd "$PROJECT_DIR" && pwd)"

# Kiểm tra thư mục images
if [ ! -d "$PROJECT_ABS/images" ]; then
    # Kiểm tra xem có ảnh trực tiếp trong thư mục không
    IMG_COUNT=$(find "$PROJECT_ABS" -maxdepth 1 -type f \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.tif" -o -iname "*.tiff" -o -iname "*.dng" \) | wc -l)
    if [ "$IMG_COUNT" -gt 0 ]; then
        echo "[Thông báo] Tìm thấy $IMG_COUNT ảnh nằm trực tiếp trong '$PROJECT_ABS'."
        echo "[Thông báo] Đang tự động tạo thư mục 'images' và liên kết các file ảnh vào..."
        mkdir -p "$PROJECT_ABS/images"
        find "$PROJECT_ABS" -maxdepth 1 -type f \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.tif" -o -iname "*.tiff" -o -iname "*.dng" \) -exec ln -f {} "$PROJECT_ABS/images/" \; 2>/dev/null || \
        find "$PROJECT_ABS" -maxdepth 1 -type f \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.tif" -o -iname "*.tiff" -o -iname "*.dng" \) -exec cp {} "$PROJECT_ABS/images/" \;
    else
        echo "Lỗi: Không tìm thấy thư mục 'images' bên trong '$PROJECT_ABS', và không có file ảnh nào ở thư mục gốc!"
        echo "Vui lòng đặt các ảnh cần ghép vào thư mục: $PROJECT_ABS/images/"
        exit 1
    fi
fi

NUM_IMAGES=$(find "$PROJECT_ABS/images" -maxdepth 1 -type f \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.tif" -o -iname "*.tiff" -o -iname "*.dng" \) | wc -l)
if [ "$NUM_IMAGES" -eq 0 ]; then
    echo "Lỗi: Thư mục '$PROJECT_ABS/images' không chứa file ảnh nào (.jpg, .tif, .dng)!"
    exit 1
fi

echo "================================================================================"
echo "BẮT ĐẦU XỬ LÝ ẢNH TRỰC GIAO VỚI OPENDROONEMAP"
echo "================================================================================"
echo "Dự án: $PROJECT_ABS"
echo "Số lượng ảnh: $NUM_IMAGES"
echo "Tùy chọn bổ sung: $@"
echo "--------------------------------------------------------------------------------"

# Kiểm tra xem có terminal tương tác không
DOCKER_FLAGS="-i"
if [ -t 0 ] && [ -t 1 ]; then
    DOCKER_FLAGS="-ti"
fi

# Chạy Docker ODM với user hiện tại và thư mục làm việc /tmp (để các công cụ ghi file tạm không bị lỗi quyền)
docker run $DOCKER_FLAGS --rm \
    --user "$(id -u):$(id -g)" \
    -w /tmp \
    -v "$PROJECT_ABS":/datasets/project \
    opendronemap/odm:latest \
    --project-path /datasets project "$@"

echo "================================================================================"
echo "XỬ LÝ HOÀN TẤT!"
echo "================================================================================"
if [ -f "$PROJECT_ABS/odm_orthophoto/odm_orthophoto.tif" ]; then
    echo "Ảnh trực giao GeoTIFF đã được tạo thành công tại:"
    echo "  -> $PROJECT_ABS/odm_orthophoto/odm_orthophoto.tif"
    ls -lh "$PROJECT_ABS/odm_orthophoto/odm_orthophoto.tif"
fi

if [ -f "$PROJECT_ABS/odm_dem/dsm.tif" ]; then
    echo "Mô hình bề mặt DSM GeoTIFF:"
    echo "  -> $PROJECT_ABS/odm_dem/dsm.tif"
fi
