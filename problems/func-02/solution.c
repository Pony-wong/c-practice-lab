#include <stdio.h>

int digit_sum(int n) {
    int sum = 0;
    while (n > 0) {
        sum += n % 10;
        n /= 10;
    }
    return sum;
}

int main(void) {
    int n;
    scanf("%d", &n);
    while (n >= 10) {
        n = digit_sum(n);
    }
    printf("%d\n", n);
    return 0;
}
