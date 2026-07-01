<template>
	<view class="person-container">
		<view v-if="isLogin && !isProfileCompleted" class="notice-bar" @click="goToInitProfile">
			<view class="notice-inner">
				<text class="notice-icon">🥗</text>
				<text class="notice-text">完善资料，开启AI定制健康食谱</text>
				<text class="notice-link">去完善 ></text>
			</view>
		</view>

		<view class="header-section">
			<view class="user-info-box" @click="handleEditClick">
				<image class="avatar" :src="BASE_URL + userInfo.avatar" mode="aspectFill"></image>
				<view class="name-box">
					<view class="name-row">
						<text class="username">{{ userInfo.username}}</text>
						<text v-if="isLogin" class="edit-icon">✎</text>
					</view>
					<text class="phone">{{ formattedPhone }}</text>
				</view>
			</view>
		</view>

		<view class="health-card">
			<view class="card-header">
				<text class="card-title">实时身体指标</text>
				<text class="goal-tag" v-if="isLogin">{{ dietGoalLabel }}</text>
			</view>
			<view class="stats-row">
				<view class="stat-item">
					<view class="value-group">
						<text class="value">{{ healthData.weight || '--' }}</text>
						<text class="unit">kg</text>
					</view>
					<text class="label">体重</text>
				</view>
				<view class="stat-item">
					<view class="value-group">
						<text class="value">{{ healthData.height || '--' }}</text>
						<text class="unit">cm</text>
					</view>
					<text class="label">身高</text>
				</view>
				<view class="stat-item">
					<view class="value-group">
						<text class="value">{{ bmiValue || '--' }}</text>
						<view v-if="bmiValue" class="bmi-badge" :style="{ backgroundColor: bmiRisk.color }">
							{{ bmiRisk.text }}
						</view>
					</view>
					<text class="label">BMI指数</text>
				</view>
			</view>
		</view>

		<view class="section-title">健康管理</view>
		<view class="menu-group">
			<view class="menu-item" @click="goToHealthCondition">
				<view class="menu-left">
					<text class="menu-icon">📋</text>
					<text class="menu-label">健康状况与饮食禁忌</text>
				</view>
				<view class="menu-right">
					<text class="tag-count" v-if="healthConditionCount > 0">{{ healthConditionCount }}项</text>
					<text class="menu-arrow">></text>
				</view>
			</view>
		</view>

		<view class="section-title">帮助与支持</view>
		<view class="menu-group">
			<view class="menu-item" @click="showComingSoon('常见问题')">
				<view class="menu-left">
					<text class="menu-icon">❓</text>
					<text class="menu-label">常见问题 (FAQ)</text>
				</view>
				<text class="menu-arrow">></text>
			</view>
			<view class="menu-item" @click="showComingSoon('饮食百科')">
				<view class="menu-left">
					<text class="menu-icon">📚</text>
					<text class="menu-label">健康饮食百科</text>
				</view>
				<text class="menu-arrow">></text>
			</view>
			<view class="menu-item" @click="showComingSoon('意见反馈')">
				<view class="menu-left">
					<text class="menu-icon">💬</text>
					<text class="menu-label">意见反馈</text>
				</view>
				<text class="menu-arrow">></text>
			</view>
			<view class="menu-item" @click="showComingSoon('客服')">
				<view class="menu-left">
					<text class="menu-icon">🎧</text>
					<text class="menu-label">联系在线客服</text>
				</view>
				<text class="menu-arrow">></text>
			</view>
		</view>

		<view class="menu-group">
			<view class="menu-item" @click="showComingSoon('设置')">
				<view class="menu-left">
					<text class="menu-icon">⚙️</text>
					<text class="menu-label">系统设置</text>
				</view>
				<text class="menu-arrow">></text>
			</view>
		</view>

		<view v-if="isLogin" class="logout-btn" @click="handleLogout">退出登录</view>
	</view>
</template>

<script>
	import { BASE_URL } from '@/common/config.js';
	export default {
		data() {
			return {
				isLogin: false,
				isProfileCompleted: false,
				userInfo: {},
				BASE_URL:BASE_URL,
				healthData: {
					height: '',
					weight: '',
					diet_goal: 'keep',
					health_condition: []
				},
				goalMap: {
					'loss': '减脂瘦身',
					'gain': '增肌塑形',
					'keep': '保持健康',
					'medical': '慢病调理'
				}
			};
		},
		onShow() {
		        // 每次返回到这个页面，都会重新执行这里的代码
		        this.getUserInfo(); 
		    },
		computed: {
			// 手机号脱敏
			formattedPhone() {
				if (!this.isLogin) return '登录体验更多功能';
				const phone = String(this.userInfo.phone || '');
				return phone.length === 11 ? phone.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2') : phone;
			},
			// BMI 计算
			bmiValue() {
				if (this.healthData.height && this.healthData.weight) {
					const h = this.healthData.height / 100;
					return (this.healthData.weight / (h * h)).toFixed(1);
				}
				return null;
			},
			// BMI 风险评估
			bmiRisk() {
				if (!this.bmiValue) return {
					text: '',
					color: 'transparent'
				};
				const val = parseFloat(this.bmiValue);
				if (val < 18.5) return {
					text: '偏瘦',
					color: '#3498db'
				};
				if (val <= 23.9) return {
					text: '正常',
					color: '#4CAF50'
				};
				if (val <= 27.9) return {
					text: '超重',
					color: '#f39c12'
				};
				return {
					text: '肥胖',
					color: '#e74c3c'
				};
			},
			dietGoalLabel() {
				return this.goalMap[this.healthData.diet_goal] || '未设置目标';
			},
			healthConditionCount() {
				return this.healthData.health_condition ? this.healthData.health_condition.length : 0;
			}
		},
		onShow() {
			this.loadUserData();
		},
		methods: {
			loadUserData() {
			    const token = uni.getStorageSync('userToken');
			    if (token) {
			        this.isLogin = true;
			        // 1. 获取基础用户信息（昵称、头像）
			        this.userInfo = uni.getStorageSync('userInfo') || {};
			        
			        // 2. 获取档案完成状态（这是控制黄色提示条显隐的关键）
			        // 确保 init-profile 成功时 setStorageSync('is_profile_completed', true)
			        this.isProfileCompleted = uni.getStorageSync('is_profile_completed') || false;
			
			        // 3. 读取身高体重（用于计算 BMI）
			        // 使用 parseFloat 确保参与计算的是数字而非字符串
			        const h = uni.getStorageSync('user_height');
			        const w = uni.getStorageSync('user_weight');
			        this.healthData.height = h ? parseFloat(h) : '';
			        this.healthData.weight = w ? parseFloat(w) : '';
			
			        // 4. 读取目标与禁忌
			        this.healthData.diet_goal = uni.getStorageSync('user_diet_goal') || 'keep';
			        this.healthData.health_condition = uni.getStorageSync('user_health_condition') || [];
			        
			    } else {
			        // 未登录状态，重置所有展示数据
			        this.isLogin = false;
			        this.isProfileCompleted = false;
			        this.healthData = { height: '', weight: '', diet_goal: 'keep', health_condition: [] };
			    }
			},
			handleEditClick() {
				if (!this.isLogin) return uni.navigateTo({
					url: '/pages/login/login'
				});
				uni.navigateTo({
					url: '/pages/person/edit-base-info'
				});
			},
			goToInitProfile() {
				uni.navigateTo({
					url: '/pages/login/init-profile'
				});
			},
			goToHealthCondition() {
				if (!this.isLogin) return this.handleEditClick();
				uni.navigateTo({
					url: '/pages/person/health-condition'
				});
			},
			showComingSoon(name) {
				uni.showToast({
					title: `「${name}」功能研发中`,
					icon: 'none'
				});
			},
			handleLogout() {
				uni.showModal({
					title: '提示',
					content: '确定退出登录？',
					confirmColor: '#4CAF50',
					success: (res) => {
						if (res.confirm) {
							uni.clearStorageSync();
							this.isLogin = false;
							uni.reLaunch({
								url: '/pages/login/login'
							});
						}
					}
				});
			}
		}
	};
</script>

<style lang="scss">
	.person-container {
		min-height: 100vh;
		background-color: #f8fbf9;
		padding-bottom: 40rpx;

		.notice-bar {
			background-color: #fffbe6;
			padding: 20rpx 30rpx;

			.notice-inner {
				display: flex;
				align-items: center;
				background: #fff;
				padding: 15rpx 25rpx;
				border-radius: 50rpx;
				box-shadow: 0 4rpx 10rpx rgba(0, 0, 0, 0.05);
			}

			.notice-text {
				flex: 1;
				font-size: 24rpx;
				color: #856404;
				margin-left: 10rpx;
			}

			.notice-link {
				font-size: 24rpx;
				color: #4CAF50;
				font-weight: bold;
			}
		}

		.header-section {
			background: linear-gradient(135deg, #4CAF50 0%, #81C784 100%);
			height: 300rpx;
			padding: 60rpx 40rpx;

			.user-info-box {
				display: flex;
				align-items: center;

				.avatar {
					width: 130rpx;
					height: 130rpx;
					border-radius: 65rpx;
					background: #fff;
					border: 4rpx solid rgba(255, 255, 255, 0.3);
				}

				.name-box {
					margin-left: 30rpx;

					.name-row {
						display: flex;
						align-items: center;

						.username {
							font-size: 40rpx;
							font-weight: bold;
							color: #fff;
						}

						.edit-icon {
							margin-left: 12rpx;
							color: rgba(255, 255, 255, 0.7);
							font-size: 24rpx;
						}
					}

					.phone {
						font-size: 26rpx;
						color: rgba(255, 255, 255, 0.85);
						margin-top: 8rpx;
					}
				}
			}
		}

		.health-card {
			background: #fff;
			margin: -60rpx 30rpx 30rpx;
			border-radius: 24rpx;
			padding: 35rpx;
			box-shadow: 0 12rpx 30rpx rgba(0, 0, 0, 0.05);

			.card-header {
				display: flex;
				justify-content: space-between;
				margin-bottom: 30rpx;

				.card-title {
					font-size: 28rpx;
					font-weight: bold;
					color: #333;
				}

				.goal-tag {
					font-size: 20rpx;
					background: #e8f5e9;
					color: #2e7d32;
					padding: 4rpx 12rpx;
					border-radius: 6rpx;
				}
			}

			.stats-row {
				display: flex;
				justify-content: space-around;

				.stat-item {
					text-align: center;

					.value-group {
						display: flex;
						align-items: baseline;
						justify-content: center;
						position: relative;

						.value {
							font-size: 44rpx;
							font-weight: bold;
							color: #2e7d32;
						}

						.unit {
							font-size: 20rpx;
							color: #999;
							margin-left: 4rpx;
						}

						.bmi-badge {
							margin-left: 8rpx;
							font-size: 18rpx;
							color: #fff;
							padding: 2rpx 10rpx;
							border-radius: 8rpx;
							transform: translateY(-16rpx);
						}
					}

					.label {
						font-size: 22rpx;
						color: #999;
						margin-top: 6rpx;
						display: block;
					}
				}
			}
		}

		.section-title {
			font-size: 26rpx;
			color: #999;
			margin: 30rpx 40rpx 15rpx;
			font-weight: bold;
		}

		.menu-group {
			margin: 0 30rpx 20rpx;
			background: #fff;
			border-radius: 20rpx;
			overflow: hidden;

			.menu-item {
				padding: 30rpx;
				display: flex;
				justify-content: space-between;
				align-items: center;
				border-bottom: 1rpx solid #f8f8f8;

				&:active {
					background: #fcfcfc;
				}

				&:last-child {
					border-bottom: none;
				}

				.menu-left {
					display: flex;
					align-items: center;

					.menu-icon {
						font-size: 34rpx;
						margin-right: 20rpx;
					}

					.menu-label {
						font-size: 28rpx;
						color: #333;
					}
				}

				.tag-count {
					font-size: 20rpx;
					background: #FF9800;
					color: #fff;
					padding: 2rpx 12rpx;
					border-radius: 20rpx;
					margin-right: 10rpx;
				}

				.menu-arrow {
					color: #ddd;
					font-size: 24rpx;
				}
			}
		}

		.logout-btn {
			text-align: center;
			margin: 40rpx 30rpx;
			padding: 28rpx;
			background: #fff;
			color: #ff5252;
			border-radius: 20rpx;
			font-size: 28rpx;
			box-shadow: 0 4rpx 10rpx rgba(0, 0, 0, 0.02);
		}
	}
</style>