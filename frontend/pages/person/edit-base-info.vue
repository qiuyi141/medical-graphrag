<template>
	<view class="edit-container">
		<view class="profile-card">
			<view class="avatar-box" @click="changeAvatar">
				<image class="avatar" :src="formatAvatar(form.avatar)" mode="aspectFill"></image>
				<view class="camera-badge">📷</view>
			</view>
			<view class="main-info">
				<input class="nickname-input" v-model="form.username" placeholder="点击设置昵称" />
				<text class="hint-text">点击上方文字可直接修改昵称</text>
			</view>
		</view>

		<view class="section-title">账号绑定</view>
		<view class="menu-card">
			<view class="menu-item" @click="goToChangePhone">
				<view class="item-left">
					<text class="icon">📱</text>
					<text class="label">手机号码</text>
				</view>
				<view class="item-right">
					<text class="phone-text">{{ formattedPhone }}</text>
					<text class="change-btn">更换</text>
					<text class="arrow">></text>
				</view>
			</view>
		</view>

		<view class="section-title">身体指标与目标</view>
		<view class="menu-card">
			<view class="menu-item">
				<view class="item-left">
					<text class="icon">🚻</text>
					<text class="label">性别</text>
				</view>
				<view class="item-right">
					<radio-group class="gender-group" @change="e => form.gender = e.detail.value">
						<label class="gender-label">
							<radio value="M" color="#4CAF50" :checked="form.gender === 'M'" />男
						</label>
						<label class="gender-label">
							<radio value="F" color="#4CAF50" :checked="form.gender === 'F'" />女
						</label>
					</radio-group>
				</view>
			</view>

			<view class="menu-item">
				<view class="item-left">
					<text class="icon">📏</text>
					<text class="label">身高</text>
				</view>
				<view class="item-right">
					<input type="digit" v-model="form.height" placeholder="未填写" />
					<text class="unit">cm</text>
				</view>
			</view>

			<view class="menu-item">
				<view class="item-left">
					<text class="icon">⚖️</text>
					<text class="label">体重</text>
				</view>
				<view class="item-right">
					<input type="digit" v-model="form.weight" placeholder="未填写" />
					<text class="unit">kg</text>
				</view>
			</view>

			<view class="menu-item">
				<view class="item-left">
					<text class="icon">🎯</text>
					<text class="label">饮食目标</text>
				</view>
				<picker @change="bindGoalChange" :range="goals" range-key="name">
					<view class="item-right">
						<text class="value-text">{{ currentGoalName }}</text>
						<text class="arrow">></text>
					</view>
				</picker>
			</view>
		</view>

		<view class="section-title">安全设置</view>
		<view class="menu-card">
			<view class="menu-item" @click="goToForgetPassword">
				<view class="item-left">
					<text class="icon">🔒</text>
					<text class="label">修改登录密码</text>
				</view>
				<text class="arrow">></text>
			</view>
		</view>

		<button class="save-btn" @click="handleSave">确认保存</button>
	</view>
</template>

<script>
	import { BASE_URL } from '@/common/config.js';
	export default {
		data() {
			return {
				form: {
					username: '',
					phone: '',
					avatar: '',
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
		computed: {
			formattedPhone() {
				const phone = String(this.form.phone || '');
				return phone.length === 11 ? phone.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2') : '未绑定';
			},
			currentGoalName() {
				const goal = this.goals.find(g => g.key === this.form.diet_goal);
				return goal ? goal.name : '请选择';
			}
		},
		onLoad() {
			this.initFormData();
		},
		methods: {
			// 统一处理图片显示路径
			formatAvatar(path) {
				// 1. 如果路径为空，返回本地默认头像
				if (!path) return '/static/default-avatar.png';

				// 2. 如果已经是完整路径 (http开头)，直接返回
				if (path.indexOf('http') === 0) return path;

				// 3. 补全服务器地址 (注意：使用正斜杠 / )
				const serverIp = BASE_URL;

				// 4. 【核心】添加时间戳 t，防止上传新头像后因文件名相同导致浏览器显示旧缓存
				return `${serverIp}${path}?t=${new Date().getTime()}`;
			},
			// 更改头像
			changeAvatar() {
				uni.chooseImage({
					count: 1,
					success: (res) => {
						uni.uploadFile({
							url: BASE_URL +  '/user/upload_avatar/',
							filePath: res.tempFilePaths[0],
							name: 'avatar',
							header: {
								'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
							},
							success: (uploadRes) => {
								const resData = JSON.parse(uploadRes.data);
								if (resData.code === 200) {
									// 关键：将后端返回的相对路径赋值给 form.avatar
									// 这会触发 formatAvatar 重新计算，图片就会显示出来了
									this.form.avatar = resData.url;

									// 同步更新用户信息缓存
									let userInfo = uni.getStorageSync('userInfo') || {};
									userInfo.avatar = resData.url;
									uni.setStorageSync('userInfo', userInfo);

									uni.showToast({
										title: '上传成功',
										icon: 'success'
									});
									// 刷新当前网页
									setTimeout(() => {
									    window.location.reload(); 
									}, 1000);
								}
							}
						});
					}
				});
			},
			// 进入是更新暂存，确保信息最新
			initFormData() {
				const userInfo = uni.getStorageSync('userInfo');
				this.form.username = userInfo.username;
				this.form.phone = userInfo.phone;
				this.form.avatar = userInfo.avatar;
				this.form.gender = userInfo.gender;
				this.form.height = uni.getStorageSync('user_height');
				this.form.weight = uni.getStorageSync('user_weight');
				this.form.diet_goal = uni.getStorageSync('user_diet_goal');
			},
			bindGoalChange(e) {
				const index = e.detail.value;
				this.form.diet_goal = this.goals[index].key;
			},
			goToChangePhone() {
				uni.navigateTo({
					url: '/pages/login/change-phone'
				});
			},
			goToForgetPassword() {
				uni.navigateTo({
					url: '/pages/login/forget'
				});
			},
			handleSave() {
				uni.showLoading({
					title: '保存中...'
				});
				const token = uni.getStorageSync('userToken');
				uni.request({
					url: BASE_URL + '/user/update_base_info/',
					method: 'POST',
					header: {
						'Authorization': 'Bearer ' + token
					},
					data: this.form,
					success: (res) => {
						if (res.data.code === 200) {
							const remoteData = res.data.data
							// 更新本地缓存
							uni.setStorageSync('user_height', this.form.height);
							uni.setStorageSync('user_weight', this.form.weight);
							uni.setStorageSync('user_diet_goal', this.form.diet_goal);
							uni.setStorageSync('is_profile_completed', remoteData.is_profile_completed);

							let userInfo = uni.getStorageSync('userInfo') || {};
							userInfo.username = this.form.username;
							userInfo.gender = this.form.gender;
							userInfo.avatar = this.form.avatar;
							uni.setStorageSync('userInfo', userInfo);

							uni.showToast({
								title: '资料更新成功',
								icon: 'success'
							});
							setTimeout(() => uni.navigateBack(), 1000);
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
	}
</script>

<style lang="scss">
	.edit-container {
		min-height: 100vh;
		background-color: #f7f9fb;
		padding: 30rpx 30rpx 60rpx;

		.profile-card {
			background: #fff;
			border-radius: 30rpx;
			padding: 40rpx;
			display: flex;
			align-items: center;
			margin-bottom: 40rpx;

			.avatar-box {
				position: relative;
				margin-right: 30rpx;

				.avatar {
					width: 130rpx;
					height: 130rpx;
					border-radius: 65rpx;
					background: #f0f0f0;
				}

				.camera-badge {
					position: absolute;
					right: 0;
					bottom: 0;
					background: #4CAF50;
					width: 40rpx;
					height: 40rpx;
					border-radius: 20rpx;
					border: 4rpx solid #fff;
					font-size: 18rpx;
					display: flex;
					align-items: center;
					justify-content: center;
				}
			}

			.main-info {
				.nickname-input {
					font-size: 38rpx;
					font-weight: bold;
					color: #333;
					margin-bottom: 6rpx;
				}

				.hint-text {
					font-size: 22rpx;
					color: #ccc;
				}
			}
		}

		.section-title {
			font-size: 26rpx;
			color: #999;
			margin: 0 0 16rpx 10rpx;
		}

		.menu-card {
			background: #fff;
			border-radius: 24rpx;
			margin-bottom: 30rpx;

			.menu-item {
				display: flex;
				justify-content: space-between;
				align-items: center;
				padding: 32rpx 30rpx;
				border-bottom: 1rpx solid #fcfcfc;

				&:last-child {
					border-bottom: none;
				}

				.item-left {
					display: flex;
					align-items: center;

					.icon {
						margin-right: 20rpx;
						font-size: 32rpx;
					}

					.label {
						font-size: 28rpx;
						color: #444;
					}
				}

				.item-right {
					display: flex;
					align-items: center;

					.phone-text {
						font-size: 28rpx;
						color: #333;
					}

					.change-btn {
						font-size: 22rpx;
						color: #4CAF50;
						margin-left: 15rpx;
						border: 1rpx solid #4CAF50;
						padding: 2rpx 12rpx;
						border-radius: 8rpx;
					}

					.gender-label {
						font-size: 28rpx;
						color: #666;
						margin-left: 30rpx;
						display: flex;
						align-items: center;

						radio {
							transform: scale(0.8);
						}
					}

					input {
						text-align: right;
						font-size: 28rpx;
						width: 120rpx;
					}

					.unit {
						font-size: 26rpx;
						color: #999;
						margin-left: 6rpx;
					}

					.value-text {
						font-size: 28rpx;
						color: #333;
					}

					.arrow {
						color: #ccc;
						margin-left: 10rpx;
						font-size: 24rpx;
					}
				}
			}
		}

		.save-btn {
			margin-top: 50rpx;
			background: linear-gradient(to right, #4CAF50, #66BB6A);
			color: #fff;
			border-radius: 50rpx;
			font-size: 32rpx;
			font-weight: bold;
			height: 100rpx;
			line-height: 100rpx;
			box-shadow: 0 10rpx 20rpx rgba(76, 175, 80, 0.2);
		}
	}
</style>