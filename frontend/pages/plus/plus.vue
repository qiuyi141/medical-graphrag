<template>
	<view class="container">
		<view class="status-bar"></view>

		<view class="content-wrapper">
			<view class="main-card">
				<view class="image-container" @click="chooseImage">
					<image v-if="imageUrl" :src="imageUrl" mode="aspectFill" class="food-image"></image>
					<!-- 空字符串被视为 false，用来做首页展示，已有图片上传就展示图片 -->
					<view v-else class="upload-placeholder">
						<view class="circle-btn">
							<uni-icons type="camera-filled" size="40" color="#fff"></uni-icons>
						</view>
						<text class="hint-text">点击拍摄或上传今日饮食</text>
					</view>

					<view v-if="isLoading" class="analysis-overlay">
						<view class="scan-line"></view>
						<view class="loading-box">
							<text class="loading-status">AI 正在深度分析热量...</text>
						</view>
					</view>
				</view>

				<view class="result-panel" v-if="aiResponse || isLoading">
					<view class="panel-header">
						<text class="panel-title">营养分析报告</text>
						<!-- 总热量显示：初始值为0 -->
						<view v-if="estimatedCalories > 0" class="calorie-tag">
							{{ estimatedCalories }} kcal
						</view>
					</view>

					<view class="report-content">
						<!-- 当程序正在上传图片或请求 AI 接口，且此时还没有拿到结果时，会显示 skeleton 部分 -->
						<!-- 就是界面中横向展示 -->
						<view v-if="isLoading && !aiResponse" class="skeleton">
							<view class="skeleton-line short"></view>
							<view class="skeleton-line"></view>
							<view class="skeleton-line"></view>
						</view>
						<!-- 用于渲染 HTML 字符串的组件 -->
						<rich-text v-else :nodes="formattedResponse" class="ai-text"></rich-text>
					</view>
				</view>
			</view>

			<view class="tabbar-placeholder"></view>
		</view>

		<view class="footer-action" v-if="imageUrl">
			<button class="re-upload" @click="chooseImage">重新拍摄</button>
			<button class="save-btn" @click="saveToDiary" :disabled="isLoading">确认记录</button>
		</view>
	</view>
</template>

<script>
	import {
		BASE_URL
	} from '@/common/config.js';
	export default {
		data() {
			return {
				imageUrl: '',
				aiResponse: '',
				estimatedCalories: 0,
				isLoading: false,
				recordId: null
			}
		},
		computed: {
			formattedResponse() {
				if (!this.aiResponse) return '';
				// 转换换行符并加粗关键数值
				return this.aiResponse
					.replace(/\n/g, '<br/>')
					.replace(/(\d+kcal)/gi, '<span style="color:#4CAF50;font-weight:bold;">$1</span>');
			}
		},
		methods: {
			chooseImage() {
			    uni.chooseImage({
			        count: 1,
			        sizeType: ['compressed'],
			        success: (res) => {
			            this.imageUrl = res.tempFilePaths[0];
			            // 延迟执行上传，避开浏览器对连续动作的限制
			            this.$nextTick(() => {
			                this.uploadAndAnalyze(res.tempFilePaths[0]);
			            });
			        }
			    });
			},
			uploadAndAnalyze(path) {
				this.isLoading = true;
				this.aiResponse = '';
				this.estimatedCalories = 0;

				const token = uni.getStorageSync('userToken');

				uni.uploadFile({
					url: BASE_URL + '/user/diet_note/', // 对应你 Django 的路径
					filePath: path,
					name: 'file',
					header: {
						'Authorization': 'Bearer ' + token
					},
					success: (res) => {
						try {
							const result = JSON.parse(res.data);
							if (result.code === 200) {
								// 对应后端返回：analysis 和 calories
								this.aiResponse = result.data.analysis;
								this.estimatedCalories = result.data.calories;
								this.recordId = result.data.id;
							} else {
								uni.showToast({
									title: result.msg || '识别失败',
									icon: 'none'
								});
							}
						} catch (e) {
							uni.showToast({
								title: '解析数据失败',
								icon: 'none'
							});
						}
					},
					fail: () => {
						uni.showToast({
							title: '连接服务器超时',
							icon: 'none'
						});
					},
					complete: () => {
						this.isLoading = false;
					}
				});
			},
			saveToDiary() {
				uni.showLoading({
					title: '保存中...'
				});
				// 因为接口在 upload 时已经创建了记录，这里其实是“确认”操作
				setTimeout(() => {
					uni.hideLoading();
					uni.showToast({
						title: '记录已存入日记',
						duration: 1500,
						success: () => {
							this.aiResponse = ""
							// 关键：提示框成功弹出后，开启一个定时器，等待它消失后再跳转，模拟用户确认跳转弹窗机制
							setTimeout(() => {
								uni.switchTab({
									url: '/pages/plus/plus'
								});
							}, 1500);
						}
					});
				}, 500);
			}
		}
	}
</script>

<style lang="scss" scoped>
	.container {
		background-color: #f8f9fb;
		min-height: 100vh;
		display: flex;
		flex-direction: column;
	}

	.content-wrapper {
		padding: 30rpx;
		flex: 1;
	}

	.main-card {
		background: #fff;
		border-radius: 30rpx;
		overflow: hidden;
		box-shadow: 0 4rpx 24rpx rgba(0, 0, 0, 0.06);
	}

	.image-container {
		width: 100%;
		height: 560rpx;
		background-color: #f0f2f5;
		position: relative;

		.food-image {
			width: 100%;
			height: 100%;
		}
	}

	/* 解决 TabBar 遮挡的关键：底部安全区域 */
	.footer-action {
		position: fixed;
		/* 核心：计算底部距离。50px 是标准 TabBar 高度，可根据实际调整 */
		bottom: calc(var(--window-bottom) + 30rpx);
		left: 30rpx;
		right: 30rpx;
		display: flex;
		gap: 20rpx;
		z-index: 99;

		.save-btn {
			flex: 2;
			background: #4CAF50;
			color: white;
			border-radius: 50rpx;
			font-weight: bold;
			box-shadow: 0 8rpx 20rpx rgba(76, 175, 80, 0.3);
		}

		.re-upload {
			flex: 1;
			background: rgba(255, 255, 255, 0.9);
			border: 1px solid #eee;
			color: #666;
			border-radius: 50rpx;
		}
	}

	.tabbar-placeholder {
		height: 180rpx;
		/* 留出操作栏 + TabBar 的空间 */
	}

	/* AI 报告样式 */
	.result-panel {
		padding: 40rpx 30rpx;

		.panel-header {
			display: flex;
			justify-content: space-between;
			align-items: center;
			margin-bottom: 30rpx;
			border-left: 8rpx solid #4CAF50;
			padding-left: 20rpx;
		}

		.calorie-tag {
			background: #E8F5E9;
			color: #4CAF50;
			padding: 6rpx 20rpx;
			border-radius: 100rpx;
			font-size: 24rpx;
			font-weight: bold;
		}
	}

	.ai-text {
		font-size: 28rpx;
		line-height: 1.8;
		color: #444;
	}

	/* 扫描动画增强 */
	.analysis-overlay {
		position: absolute;
		inset: 0;
		background: rgba(0, 0, 0, 0.3);
		display: flex;
		justify-content: center;
		align-items: center;

		.scan-line {
			position: absolute;
			top: 0;
			width: 100%;
			height: 10rpx;
			background: linear-gradient(to bottom, transparent, #4CAF50);
			box-shadow: 0 0 20rpx #4CAF50;
			animation: scanMove 2s linear infinite;
		}
	}

	@keyframes scanMove {
		0% {
			top: 0;
		}

		100% {
			top: 100%;
		}
	}
</style>