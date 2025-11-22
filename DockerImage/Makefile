                            # 镜像名称和标签
IMAGE_NAME=unipirate/crawler
TAG=latest
PLATFORMS=linux/amd64

# 构建器名称
BUILDER=multiarch-builder

.PHONY: build push all create-builder

# 创建 buildx 构建器
create-builder:
	@docker buildx create --use --name $(BUILDER) || true
	@docker buildx inspect --bootstrap

# 构建镜像（本地测试用）
build:
	docker buildx build \
		--platform=$(PLATFORMS) \
		-t $(IMAGE_NAME):$(TAG) \
		--load .

# 构建并推送至远程仓库
push:
	docker buildx build \
		--platform=$(PLATFORMS) \
		-t $(IMAGE_NAME):$(TAG) \
		--push .

# 一键构建并推送（推荐用）
all: create-builder push