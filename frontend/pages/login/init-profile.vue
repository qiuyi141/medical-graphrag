<template>
	<view class="profile-container">
		<view class="header">
			<text class="title">完善健康档案</text>
			<text class="subtitle">AI 将根据您的身体数据提供个性化建议</text>
		</view>

		<view class="form-area">
			<view class="input-item">
				<text class="label">性别</text>
				<radio-group class="radio-group" @change="e => profile.gender = e.detail.value">
					<label class="radio-label">
						<radio value="M" color="#4CAF50" :checked="profile.gender === 'M'" />男
					</label>
					<label class="radio-label">
						<radio value="F" color="#4CAF50" :checked="profile.gender === 'F'" />女
					</label>
				</radio-group>
			</view>

			<view class="input-item">
				<text class="label">身高 (cm)</text>
				<input type="digit" v-model="profile.height" placeholder="例如: 175" placeholder-style="color:#ccc" />
			</view>

			<view class="input-item">
				<text class="label">体重 (kg)</text>
				<input type="digit" v-model="profile.weight" placeholder="例如: 65.5" placeholder-style="color:#ccc" />
			</view>

			<view class="input-item">
				<text class="label">您的饮食目标</text>
				<picker @change="bindGoalChange" :range="goals" range-key="name">
					<view class="picker-value">
						{{ goals[goalIndex].name }}
						<text class="arrow-icon">▼</text>
					</view>
				</picker>
			</view>

			<button class="submit-btn" @click="submitProfile">开启健康之旅</button>
		</view>

		<view class="skip-link" @click="handleSkip">
			<text>以后再说，先跳过</text>
		</view>
	</view>
</template>

<script>
	import { BASE_URL } from '@/common/config.js';
	export default {
		data() {
			return {
				goalIndex: 0,
				profile: {
					gender: 'M',
					height: '',
					weight: '',
					diet_goal: 'keep'
				},
				goals: [{
						name: '保持健康',
						key: 'keep'
					},
					{
						name: '减脂瘦身',
						key: 'loss'
					},
					{
						name: '增肌塑形',
						key: 'gain'
					},
					{
						name: '慢病调理',
						key: 'medical'
					}
				]
			};
		},
		onLoad() {
			// 延迟一小会儿执行检查
			setTimeout(() => {
				this.checkLogin();
			}, 100);
		},
		methods: {
			checkLogin() {
				const token = uni.getStorageSync('userToken');
				if (!token) {
					// 只有真的没 Token 时才踢回登录
					uni.reLaunch({
						url: '/pages/login/login'
					});
					return;
				}
			},
			bindGoalChange(e) {
				this.goalIndex = e.detail.value;
				this.profile.diet_goal = this.goals[this.goalIndex].key;
			},
			handleSkip() {
				uni.switchTab({
					url: '/pages/person/person'
				});
			},
			submitProfile() {
				const {
					height,
					weight
				} = this.profile;
				if (!height || !weight) {
					return uni.showToast({
						title: '身高体重不能为空',
						icon: 'none'
					});
				}

				uni.showLoading({
					title: '同步档案中...'
				});

				uni.request({
					url: BASE_URL +  '/user/init_profile/',
					method: 'POST',
					header: {
						'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
					},
					data: this.profile,
					success: (res) => {
						// 后端返回的是 JsonResponse，UniApp 会自动解析 res.data
						if (res.data.code === 200) {
							const remoteData = res.data.data;

							// 1. 确保证书发放：状态设为 true
							uni.setStorageSync('is_profile_completed', remoteData.is_profile_completed);

							// 2. 存入具体的数值（确保 person 页面 BMI 计算准确）
							uni.setStorageSync('user_height', remoteData.height);
							uni.setStorageSync('user_weight', remoteData.weight);

							// 3. 更新完整的用户信息缓存
							let userInfo = uni.getStorageSync('userInfo') || {};
							// 将后端更新后的字段合并进去
							Object.assign(userInfo, remoteData);
							uni.setStorageSync('userInfo', userInfo);

							uni.showToast({
								title: '健康档案已激活',
								icon: 'success'
							});

							// 4. 返回个人中心
							setTimeout(() => {
								uni.switchTab({
									url: '/pages/person/person'
								});
							}, 1500);
						} else {
							uni.showToast({
								title: res.data.msg,
								icon: 'None'
							});
						}
					}
				});
			}
		}
	};
</script>

<style lang="scss">
	/* 样式微调，符合健康色系 */
	.profile-container {
		padding: 60rpx;
		background-color: #fff;
		min-height: 100vh;

		.header {
			margin: 40rpx 0 80rpx;

			.title {
				font-size: 46rpx;
				font-weight: bold;
				color: #333;
				display: block;
			}

			.subtitle {
				font-size: 26rpx;
				color: #999;
				margin-top: 16rpx;
				display: block;
			}
		}

		.input-item {
			margin-bottom: 40rpx;

			.label {
				font-size: 28rpx;
				font-weight: bold;
				color: #444;
				margin-bottom: 20rpx;
				display: block;
			}

			input,
			.picker-value {
				background: #f1f5f2; // 极淡的绿色基调
				height: 100rpx;
				line-height: 100rpx;
				padding: 0 30rpx;
				border-radius: 16rpx;
				font-size: 30rpx;
			}

			.radio-group {
				display: flex;
				gap: 60rpx;
				padding: 10rpx 0;

				.radio-label {
					display: flex;
					align-items: center;
					font-size: 30rpx;
				}
			}

			.arrow-icon {
				font-size: 20rpx;
				color: #aaa;
				margin-left: 10rpx;
			}
		}

		.submit-btn {
			background: linear-gradient(to right, #4CAF50, #66BB6A);
			color: white;
			border-radius: 50rpx;
			margin-top: 80rpx;
			height: 100rpx;
			line-height: 100rpx;
			font-size: 32rpx;
			border: none;
			box-shadow: 0 10rpx 20rpx rgba(76, 175, 80, 0.2);
		}

		.skip-link {
			text-align: center;
			margin-top: 40rpx;

			text {
				font-size: 26rpx;
				color: #bbb;
				text-decoration: underline;
			}
		}
	}
</style>