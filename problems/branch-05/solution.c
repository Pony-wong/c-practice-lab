#include <stdio.h>

int main(void) {
    int age, price;
    scanf("%d", &age);
    if (age < 6) {
        price = 0;
    } else if (age >= 60) {
        price = 10;
    } else {
        price = 20;
    }
    printf("%d\n", price);
    return 0;
}
