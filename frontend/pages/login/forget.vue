<template>
	<view class="forget-container">
		<view class="header">
			<text class="title">重置密码</text>
			<view class="line"></view>
		</view>

		<view class="form-area">
			<view class="input-group">
				<view class="label">手机号</view>
				<view class="input-wrapper">
					<input type="number" v-model="formData.phone" placeholder="请输入注册手机号" maxlength="11" />
				</view>
			</view>

			<view class="input-group">
				<view class="label">验证码</view>
				<view class="input-wrapper code-container">
					<input type="number" v-model="formData.code" placeholder="6位验证码" maxlength="6" />
					<view class="v-line"></view>
					<text :class="['get-code', isWaiting ? 'disabled' : '']" @click="getVerifyCode">
						{{ isWaiting ? `${countdown}s` : '获取验证码' }}
					</text>
				</view>
			</view>

			<view class="input-group">
				<view class="label">设置新密码</view>
				<view class="input-wrapper">
					<input type="password" v-model="formData.password" placeholder="6-16位字母或数字" />
				</view>
			</view>

			<view class="input-group">
				<view class="label">确认新密码</view>
				<view class="input-wrapper">
					<input type="password" v-model="formData.confirmPassword" placeholder="请再次输入新密码" />
				</view>
			</view>

			<button class="submit-btn" :loading="loading" @click="handleReset">确认重置</button>

			<view class="footer-links">
				<text class="back-text" @click="goBack">返回登录</text>
			</view>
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
				formData: {
					phone: '',
					code: '',
					password: '',
					confirmPassword: ''
				},
				// 获取验证状态设置
				isWaiting: false,
				// 60计时
				countdown: 60,
				loading: false,
				timer: null
			};
		},
		methods: {
			// 发送验证码
			getVerifyCode() {
				// 是否点击：获取验证码
				if (this.isWaiting) return;
				// 判断手机号是否符合格式
				if (!/^1[3-9]\d{9}$/.test(this.formData.phone)) {
					return uni.showToast({
						title: '手机号格式不正确',
						icon: 'none'
					});
				}

				uni.showLoading({
					title: '发送中...'
				});

				// 发送请求
				uni.request({
					url: BASE_URL + '/user/send_reset_code/',
					method: 'POST',
					// 将手机号发送到后端用来验证
					data: {
						phone: this.formData.phone
					},
					success: (res) => {
						// 请求成功，立即隐藏
						uni.hideLoading();
						if (res.data.code === 200) {
							// 倒计时
							this.startTimer();
							uni.showModal({
								title: '发送成功',
								content: `验证码已发送至 ${this.formData.phone}，请注意查收。`,
								showCancel: false,
								confirmText: '我知道了'
							});
						} else {
							uni.showToast({
								title: res.data.msg,
								icon: 'none'
							});
						}
						fail: () => {
							uni.hideLoading();
							uni.showToast({
								title: '服务器连接失败',
								icon: 'none'
							});
						}
					}
				});
			},
			// 实现验证码倒计时60秒后过期
			startTimer() {
				// 让按钮立即变成灰色且无法点击。
				this.isWaiting = true;
				// setInterval：定时器，即 1 秒，大括号里的代码就会被执行一次。
				this.timer = setInterval(() => {
					if (this.countdown > 1) {
						this.countdown--;
					} else {
						clearInterval(this.timer);
						this.isWaiting = false;
						this.countdown = 60;
					}
				}, 1000);
			},
			handleReset() {
				const {
					phone,
					code,
					password,
					confirmPassword
				} = this.formData;

				// 前端基础校验
				if (!phone || !code || !password) return uni.showToast({
					title: '请填写完整',
					icon: 'none'
				});
				if (password !== confirmPassword) return uni.showToast({
					title: '两次密码不一致',
					icon: 'none'
				});
				if (password.length < 6) return uni.showToast({
					title: '密码过短',
					icon: 'none'
				});

				this.loading = true; // 防止重复提交和进入转圈加载状态并自动禁用点击
				uni.request({
					url: BASE_URL + '/user/forget/',
					method: 'POST',
					data: {
						phone,
						code,
						password
					}, // 发送给后端新密码
					success: (res) => {
						if (res.data.code === 200) {
							uni.showToast({
								title: '重置成功，请登录'
							});
							setTimeout(() => {
								// 使用 reLaunch 销毁所有页面，跳转到登录页
								uni.reLaunch({
									url: '/pages/login/login'
								});
							}, 1500);
						} else {
							uni.showToast({
								title: res.data.msg,
								icon: 'none'
							});
						}
					},
					complete: () => {
						this.loading = false;
					}
				});
			},
			goBack() {
				uni.navigateBack();
			}
		}
	};
</script>

<style lang="scss" scoped>
	.forget-container {
		padding: 80rpx 50rpx;
		background-color: #ffffff;
		min-height: 100vh;

		.header {
			margin-bottom: 60rpx;

			.title {
				font-size: 56rpx;
				font-weight: 600;
				color: #333;
			}

			.line {
				width: 60rpx;
				height: 8rpx;
				background: #007aff;
				margin-top: 20rpx;
				border-radius: 4rpx;
			}
		}

		.input-group {
			margin-bottom: 40rpx;

			.label {
				font-size: 28rpx;
				color: #666;
				margin-bottom: 16rpx;
				margin-left: 10rpx;
			}

			.input-wrapper {
				background-color: #f5f6fa;
				border-radius: 20rpx;
				padding: 24rpx 30rpx;
				display: flex;
				align-items: center;

				input {
					flex: 1;
					font-size: 30rpx;
				}
			}
		}

		.code-container {
			.v-line {
				width: 2rpx;
				height: 40rpx;
				background-color: #ddd;
				margin: 0 20rpx;
			}

			.get-code {
				font-size: 28rpx;
				color: #007aff;
				font-weight: 500;

				&.disabled {
					color: #999;
				}
			}
		}

		.submit-btn {
			width: 100%;
			height: 100rpx;
			line-height: 100rpx;
			background: linear-gradient(to right, #007aff, #0056b3);
			color: #ffffff;
			border-radius: 50rpx;
			margin-top: 80rpx;
			font-size: 32rpx;
			font-weight: bold;
			border: none;

			&:active {
				opacity: 0.8;
			}
		}

		.footer-links {
			margin-top: 40rpx;
			text-align: center;

			.back-text {
				font-size: 26rpx;
				color: #999;
				text-decoration: underline;
			}
		}
	}
</style>